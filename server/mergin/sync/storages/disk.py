# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial
import os
import io
import tempfile
import time
import uuid
import logging
from contextlib import contextmanager

from flask import current_app
from pygeodiff import GeoDiff, GeoDiffLibError
from pygeodiff.geodifflib import GeoDiffLibConflictError
from gevent import sleep
from result import Err, Ok, Result

from .storage import ProjectStorage, FileNotFound, InitializationError
from ...app import db
from ...otel.tracing import traced, set_span_attributes, mark_span_failed
from ..utils import (
    generate_checksum,
    is_versioned_file,
)
from ..files import mergin_secure_filename, ProjectFile, File


def save_to_file(stream, path, max_size=None):
    """Save readable object in file while yielding to gevent hub.

    :param stream: object implementing readable interface
    :param path: destination file path
    :param max_size: limit for file size
    """
    directory = os.path.abspath(os.path.dirname(path))
    os.makedirs(directory, exist_ok=True)
    with open(path, "wb") as output:
        writer = io.BufferedWriter(output, buffer_size=32768)
        size = 0
        while True:
            part = stream.read(4096)
            sleep(0)  # to unblock greenlet
            if part:
                size += len(part)
                if max_size and size > max_size:
                    raise IOError()
                writer.write(part)
            else:
                writer.flush()
                break


def copy_file(src, dest):
    """Custom implementation of copying file by chunk with yielding to gevent hub.

    see save_to_file

    :params src: abs path to file
    :type src: str, path-like object
    :params dest: abs path to destination file
    :type dest: str, path-like object
    """
    if not os.path.isfile(src):
        raise FileNotFoundError(src)
    directory = os.path.abspath(os.path.dirname(dest))
    os.makedirs(directory, exist_ok=True)
    with open(src, "rb") as input:
        save_to_file(input, dest)


def copy_dir(src, dest):
    """Custom implementation of recursive copy of directory with yielding to gevent hub.

    :params src: abs path to dir
    :type src: str, path-like object
    :params dest: destination folder
    :type dest: str, path-like object
    """
    if not os.path.isdir(src):
        raise NotADirectoryError(src)
    for root, dirs, files in os.walk(src):
        for file in files:
            abs_path = os.path.abspath(os.path.join(root, file))
            rel_path = os.path.relpath(abs_path, start=src)
            copy_file(abs_path, os.path.join(dest, rel_path))


def move_to_tmp(src, dest=None):
    """Custom handling of file/directory removal by moving it to regularly cleaned tmp folder.
    This is mainly to avoid using standard tools which could cause blocking gevent hub for large files.

    :params src: abs path to file/directory
    :type src: str, path-like object
    :params dest: subdir in temp folder (e.g. transaction_id), defaults to None
    :type dest: str, path-like object
    :returns: path where file is moved to
    :rtype: str, path-like object
    """
    if not os.path.exists(src):
        return
    dest = dest if dest else str(uuid.uuid4())
    temp_path = os.path.join(
        current_app.config["TEMP_DIR"], dest, os.path.basename(src)
    )
    try:
        os.renames(src, temp_path)
    except OSError as e:
        # in the case of specific cross-device error [Errno 18] Invalid cross-device link
        # just rename it within the same root with prefix 'delete-me' for easier custom cleanup
        if e.errno == 18:
            if src.startswith(current_app.config["LOCAL_PROJECTS"]):
                root = current_app.config["LOCAL_PROJECTS"]
            elif src.startswith(current_app.config["GEODIFF_WORKING_DIR"]):
                root = current_app.config["GEODIFF_WORKING_DIR"]
            else:
                root = tempfile.gettempdir()
            temp_path = os.path.join(root, "delete-me-" + dest, os.path.basename(src))
            try:
                os.renames(src, temp_path)
            except OSError as rename_err:
                logging.error(f"Failed to move {src} to tmp: {rename_err}")
                return None
        else:
            raise
    return temp_path


class DiskStorage(ProjectStorage):
    def __init__(self, project):
        super(DiskStorage, self).__init__(project)
        self.projects_dir = current_app.config["LOCAL_PROJECTS"]
        self.project_dir = self._project_dir()
        self.geodiff = GeoDiff()
        self.gediff_log = io.StringIO()
        self.geodiff_working_dir = os.path.abspath(
            os.path.join(
                current_app.config["GEODIFF_WORKING_DIR"],
                self.project.storage_params["location"],
                str(uuid.uuid4()),
            )
        )
        self.diffs_dir = os.path.join(self.project_dir, "diffs")

        def _logger_callback(level, text_bytes):
            text = text_bytes.decode()
            if level == GeoDiff.LevelError:
                self.gediff_log.write(f"GEODIFF ERROR: {text} \n")
            elif level == GeoDiff.LevelWarning:
                self.gediff_log.write(f"GEODIFF WARNING: {text} \n")
            else:
                self.gediff_log.write(f"GEODIFF INFO: {text} \n")

        self.geodiff.set_logger_callback(_logger_callback)

    @contextmanager
    def geodiff_copy(self, file):
        """Copy project file from live storage to geodiff temp storage for further actions.
        If file cannot be copied then as a fallback it creates _tmp file next to original file.
        Temporary copy is removed on exit.
        """
        file_path = file.replace(self.project_dir, "").lstrip(os.path.sep)
        file_copy = os.path.join(self.geodiff_working_dir, file_path)
        try:
            with traced(
                "storage.geodiff_copy", {"mergin.file.size": os.path.getsize(file)}
            ):
                copy_file(file, file_copy)
            yield file_copy
        except OSError as e:
            logging.warning(f"Copy to geodiff dir failed: {str(e)}")
            # fallback to live directory
            file_copy = file + "_tmp"
            copy_file(file, file_copy)
            yield file_copy
        finally:
            move_to_tmp(file_copy)

    def flush_geodiff_logger(self):
        """Push content to stdout and then reset."""
        logging.warning(self.gediff_log.getvalue())
        self.gediff_log.seek(0)
        self.gediff_log.truncate()

    def _project_dir(self):
        project_dir = os.path.abspath(
            os.path.join(self.projects_dir, self.project.storage_params["location"])
        )
        return project_dir

    def initialize(self, template_project=None, excluded_files=None):
        if os.path.exists(self.project_dir):
            raise InitializationError(
                "Project directory already exists: {}".format(self.project_dir)
            )

        os.makedirs(self.project_dir)

        if template_project:
            ws = self.project.workspace
            if not ws:
                raise InitializationError("Namespace does not exist")
            if ws.disk_usage() + template_project.disk_usage > ws.storage:
                self.delete()
                raise InitializationError("Disk quota reached")
            if excluded_files is None:
                excluded_files = []

            for file in template_project.files:
                if os.path.basename(file.path) in excluded_files:
                    continue
                src = os.path.join(template_project.storage.project_dir, file.location)
                dest = os.path.join(
                    self.project_dir,
                    os.path.join("v1", mergin_secure_filename(file.path)),
                )
                if not os.path.isfile(src):
                    template_project.storage.restore_versioned_file(
                        file.path, template_project.latest_version
                    )
                try:
                    copy_file(src, dest)
                except (FileNotFoundError, IOError):
                    self.delete()
                    raise InitializationError(
                        "IOError: failed to copy '{}' to '{}'", src, dest
                    )
                except Exception as e:
                    self.delete()
                    raise InitializationError(str(e))

    def ensure_latest_file(self, file: ProjectFile) -> bool:
        """Make sure the latest version of a project file exists on disk.

        Full gpkg files from diff updates are not kept forever (see optimize_storage) and might be missing.
        Missing file is reconstructed from basefile and diffs if possible.
        Returns True if file exists.
        """
        if os.path.exists(os.path.join(self.project_dir, file.location)):
            return True

        logging.warning(
            f"Missing latest file {file.location} in project {self.project.id}, trying to restore it"
        )
        self.restore_versioned_file(file.path, self.project.latest_version)
        return os.path.exists(os.path.join(self.project_dir, file.location))

    def file_size(self, file):
        file_path = os.path.join(self.project_dir, file)
        if not os.path.exists(file_path):
            raise FileNotFound("File {} not found.".format(file))
        return os.path.getsize(file_path)

    def file_path(self, file):
        path = os.path.join(self.project_dir, file)
        if not os.path.exists(path):
            raise FileNotFound("File {} not found.".format(file))
        return path

    def read_file(self, path, block_size=4096):
        file_path = os.path.join(self.project_dir, path)

        # do input validation outside generator to execute immediately
        if not os.path.exists(file_path):
            raise FileNotFound("File {} not found.".format(path))

        def _generator():
            with open(file_path, "rb") as f:
                while True:
                    data = f.read(block_size)
                    sleep(0)
                    if data:
                        yield data
                    else:
                        break

        return _generator()

    @traced("geodiff.apply_diff")
    def apply_diff(
        self, current_file: ProjectFile, diff_file: str, patched_file: str
    ) -> Result:
        """Apply geodiff diff file on current gpkg basefile. Creates GeodiffActionHistory record of the action.
        Returns checksum and size of generated file. If action fails it returns geodiff error message.
        """
        from ..models import GeodiffActionHistory, ProjectVersion

        v_name = ProjectVersion.to_v_name(self.project.next_version())
        if not self.ensure_latest_file(current_file):
            return Err(
                f"Basefile {current_file.location} is missing and could not be restored"
            )
        basefile = os.path.join(self.project_dir, current_file.location)
        set_span_attributes(
            {
                "mergin.project.id": str(self.project.id),
                "mergin.file.path": current_file.path,
                "mergin.file.size": current_file.size,
                "mergin.diff.size": os.path.getsize(diff_file),
                "mergin.version": v_name,
            }
        )
        # create local copy of basefile which will be updated in next version and changeset needed
        # TODO this can potentially fail for large files
        logging.info(f"Apply changes: copying {basefile} to {patched_file}")
        start = time.time()
        with self.geodiff_copy(diff_file) as changeset_tmp, self.geodiff_copy(
            basefile
        ) as patchedfile_tmp:
            copy_time = time.time() - start
            logging.info(f"Copying finished in {copy_time} s")
            try:
                # clean geodiff logger
                self.flush_geodiff_logger()
                logging.info(
                    f"Geodiff: apply changeset {diff_file} of size {os.path.getsize(diff_file)} with changes to {patched_file}"
                )
                with traced("geodiff.apply_changeset") as apply_step:
                    self.geodiff.apply_changeset(patchedfile_tmp, changeset_tmp)
                geodiff_apply_time = apply_step.duration
                # track performance of geodiff action
                base_version = current_file.location.split("/")[0]
                gh = GeodiffActionHistory(
                    self.project.id,
                    base_version,
                    current_file.path,
                    current_file.size,
                    v_name,
                    "apply_changes",
                    diff_file,
                )
                gh.copy_time = copy_time
                gh.geodiff_time = geodiff_apply_time
                logging.info(f"Changeset applied in {geodiff_apply_time} s")
                # move constructed file where is belongs
                logging.info(f"Apply changes: moving patchfile {patchedfile_tmp}")
                with traced("storage.copy_file") as copy_step:
                    copy_file(patchedfile_tmp, patched_file)
                gh.copy_time = copy_time + copy_step.duration

                # TODO this can potentially fail for large files
                logging.info(f"Apply changes: calculating checksum of {patched_file}")
                with traced("storage.checksum") as checksum_step:
                    checksum = generate_checksum(patchedfile_tmp)
                checksumming_time = checksum_step.duration
                gh.checksum_time = checksumming_time
                logging.info(f"Checksum calculated in {checksumming_time} s")
                db.session.add(gh)
                return Ok(
                    (
                        checksum,
                        os.path.getsize(patchedfile_tmp),
                    )
                )
            except (GeoDiffLibError, GeoDiffLibConflictError):
                mark_span_failed(self.gediff_log.getvalue())
                move_to_tmp(diff_file)
                return Err(self.gediff_log.getvalue())

    @traced("geodiff.construct_diff")
    def construct_diff(
        self,
        current_file: ProjectFile,
        diff_file: str,
        uploaded_file: str,
    ) -> Result:
        """Construct geodiff diff file from uploaded gpkg and current basefile. Returns diff metadata as a result.
        If action fails it returns geodiff error message.
        """
        if not self.ensure_latest_file(current_file):
            return Err(
                f"Basefile {current_file.location} is missing and could not be restored"
            )
        basefile = os.path.join(self.project_dir, current_file.location)
        diff_name = os.path.basename(diff_file)
        set_span_attributes(
            {
                "mergin.project.id": str(self.project.id),
                "mergin.file.path": current_file.path,
                "mergin.file.size": current_file.size,
                "mergin.upload.size": os.path.getsize(uploaded_file),
            }
        )
        with self.geodiff_copy(basefile) as basefile_tmp, self.geodiff_copy(
            uploaded_file
        ) as uploaded_file_tmp:
            try:
                # create changeset next to uploaded file copy
                changeset_tmp = os.path.join(
                    os.path.dirname(uploaded_file_tmp),
                    diff_name + "_tmp",
                )
                self.flush_geodiff_logger()
                logging.info(
                    f"Geodiff: create changeset {diff_file} from {uploaded_file}"
                )
                with traced("geodiff.create_changeset"):
                    self.geodiff.create_changeset(
                        basefile_tmp, uploaded_file_tmp, changeset_tmp
                    )
                copy_file(changeset_tmp, diff_file)
                return Ok(
                    (
                        generate_checksum(changeset_tmp),
                        os.path.getsize(changeset_tmp),
                    )
                )
            except (GeoDiffLibError, GeoDiffLibConflictError) as e:
                mark_span_failed(self.gediff_log.getvalue())
                # diff is not possible to create - file will be overwritten
                move_to_tmp(diff_file)
                return Err(self.gediff_log.getvalue())
            finally:
                move_to_tmp(changeset_tmp)

    def delete(self):
        move_to_tmp(self.project_dir)

    def restore_versioned_file(self, file: str, version: int):
        """
        For removed versioned files tries to restore full file in particular project version
        using file diffs history (latest basefile and sequence of diffs).

        :param file: path of file in project to recover
        :param version: project version (e.g. 2)
        """
        from ..models import (
            GeodiffActionHistory,
            ProjectVersion,
            FileHistory,
            ProjectFilePath,
        )

        if not is_versioned_file(file):
            return

        # if project version is not found, return it
        project_version = ProjectVersion.query.filter_by(
            project_id=self.project.id, name=version
        ).first()
        if not project_version:
            return

        # check actual file from the version files
        file_found = next((i for i in project_version.files if i.path == file), None)

        # check the location that we found on the file
        if not file_found or os.path.exists(
            os.path.join(self.project_dir, file_found.location)
        ):
            return

        file_id = (
            ProjectFilePath.query.filter_by(path=file, project_id=self.project.id)
            .first()
            .id
        )

        base_meta, diffs = FileHistory.diffs_chain(file_id, version)
        if not (base_meta and diffs):
            return

        if not os.path.exists(base_meta.abs_path):
            logging.error(
                f"restore_versioned_file: basefile {base_meta.abs_path} is missing, unable to restore {file} at v{version}"
            )
            return

        diffs_size = sum(os.path.getsize(d.abs_path) for d in diffs)
        logging.info(
            f"restore_versioned_file: file={file} target_version={version} "
            f"basefile={base_meta.abs_path} basefile_size={base_meta.size} "
            f"diffs={len(diffs)} diffs_total_size={diffs_size}"
        )

        with traced(
            "storage.restore_versioned_file",
            {
                "mergin.project.id": str(self.project.id),
                "mergin.file.path": file,
                "mergin.file.size": base_meta.size,
                "mergin.diff.count": len(diffs),
                "mergin.diff.size": diffs_size,
                "mergin.version": ProjectVersion.to_v_name(version),
            },
        ):
            start = time.time()
            with self.geodiff_copy(base_meta.abs_path) as restored_file:
                copy_time = time.time() - start
                logging.info(
                    f"Restore file: {base_meta.abs_path} copied to {restored_file} in {copy_time} s"
                )
                try:
                    self.flush_geodiff_logger()  # clean geodiff logger
                    changeset = os.path.join(
                        self.geodiff_working_dir,
                        os.path.basename(base_meta.abs_path) + "-diff",
                    )
                    if len(diffs) > 1:
                        # concatenate multiple diffs into single one
                        partials = [d.abs_path for d in diffs]
                        with traced(
                            "geodiff.concat_changes", {"mergin.diff.count": len(diffs)}
                        ):
                            self.geodiff.concat_changes(partials, changeset)
                    else:
                        copy_file(diffs[0].abs_path, changeset)

                    logging.info(
                        f"Geodiff: apply changeset {changeset} of size {os.path.getsize(changeset)}"
                    )

                    with traced("geodiff.apply_changeset") as apply_step:
                        self.geodiff.apply_changeset(restored_file, changeset)
                    # track geodiff event for performance analysis
                    gh = GeodiffActionHistory(
                        self.project.id,
                        ProjectVersion.to_v_name(base_meta.version.name),
                        base_meta.path,
                        base_meta.size,
                        ProjectVersion.to_v_name(project_version.name),
                        "restore_file",
                        changeset,
                    )
                    apply_time = apply_step.duration
                    gh.geodiff_time = apply_time
                    logging.info(f"Changeset applied in {apply_time} s")
                except (GeoDiffLibError, GeoDiffLibConflictError):
                    mark_span_failed(self.gediff_log.getvalue())
                    project_workspace = self.project.workspace.name
                    logging.exception(
                        f"Failed to restore file: {self.gediff_log.getvalue()} from project {project_workspace}/{self.project.name}"
                    )
                    return
                finally:
                    move_to_tmp(changeset)
                # move final restored file to place where it is expected (only after it is successfully created)
                logging.info(
                    f"Copying restored file to expected location {file_found.location}"
                )
                with traced("storage.copy_file") as copy_step:
                    copy_file(
                        restored_file,
                        os.path.join(self.project_dir, file_found.location),
                    )
                logging.info(f"File copied in {copy_step.duration} s")
                copy_time += copy_step.duration
                gh.copy_time = copy_time
                db.session.add(gh)
                db.session.commit()
