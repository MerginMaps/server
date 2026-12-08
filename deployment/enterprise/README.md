# Mergin Maps Enterprise Edition Deployment

Suitable for Ubuntu servers, single-node deployment using Docker Compose and system NGINX as a reverse proxy.

> [!IMPORTANT]
> Docker images for Mergin Maps Enterprise Edition are stored in private Dockerhub repositories.
> To access them, you need a Mergin Maps Enterprise [subscription](https://merginmaps.com/pricing).
> Please contact the Mergin Maps [sales team](https://merginmaps.com/contact-sales)!

## Load Docker Images, Configure, and Run Mergin Maps Stack

Login to dockerhub (you should have already received your access token from Mergin Maps team).
To run Mergin Maps, you need to load local Docker images (if any). Make sure you have access to Lutra's repositories. You can check this by running:

```shell
docker pull lutraconsulting/merginmaps-backend-ee:2025.7.3
```

Then modify the [docker-compose file](docker-compose.yml) and create the environment file `.prod.env` from `.env.template`. Details about configuration can be found in the [docs](https://merginmaps.com/docs/server/install/).

```shell
cp .env.template .prod.env
```

The next step is to create a data directory for Mergin Maps (`data`) with proper permissions. If you prefer a different location, please search and replace it in the configuration files (`.prod.env`, `docker-compose.yml`). Ensure your volume is large enough since Mergin Maps stores all project files, their history, and requires space for temporary processing.

For more details about deployment, please check the [docs](https://merginmaps.com/docs/server/install/#deployment).

### Configure SSO (Optional)

For SSO deployment, you need to run the initialization script:

```shell
cd sso
bash ./sso/sso-init.sh`. 
```

This will generate a ready-to-use file with some pre-generated secrets needed for the SSO backend.  
Alternatively, and most recommended, you can manually create `.sso.env` from the provided `.sso.env.template` and generate your own secret keys as well as other relevant configurations.

Make sure if the proxy has mounted the [./sso/sso-nginx.conf](./sso/sso-nginx.conf) file in the main [docker-compose.yml](./docker-compose.yml) file.

Please follow the Mergin Maps [documentation](https://merginmaps.com/docs/server/sso-deployment/) on this topic.

### Configure WebMaps (Optional)

WebMaps support is activated with the environment variable `MAPS_ENABLED=True` in the main `.prod.env` configuration file.  
Also, check other important WebMaps-related environment variable configurations in the Mergin Maps [docs](https://merginmaps.com/docs/server/environment/#webmaps).

## Run Mergin Maps Stack

Finally, initialize your Mergin Maps stack with:

```shell
docker compose up -d
```

If you have WebMaps enabled, after the main Mergin Maps stack is initialized, simply run:

```shell
docker compose -f docker-compose.sso.yml up -d
# restart merginmaps-proxy nginx in case of any errors with connections
```

The Polis server admin panel will then be available at http://localhost:8081.

If you have WebMaps enabled, after the main Mergin Maps stack is initialized, simply run:

```shell
docker compose -f docker-compose.maps.yml up -d
```

## Admin console

The admin console (users, projects, workspaces and audit log of the whole server) runs as a separate `console` container
from the same backend image. Only users with console permission can sign in, managed with CLI on the server:

```shell
docker exec merginmaps-server flask console add <username or email> --permission write   # or read
docker exec merginmaps-server flask console list
docker exec merginmaps-server flask console remove <username or email>
```

Users with `read` permission can see everything in the console but cannot change anything. If `ENABLE_SUPERADMIN_ASSIGNMENT`
is on (default), console users with `write` permission can also grant and revoke console permissions in the console.

By default the console is served on the same domain as Mergin Maps: the admin web app at `/admin/` and its API at `/console/`.
To serve it on its own domain (e.g. `console.company.com`), which you can for example restrict to your internal network or VPN:

1. uncomment the `8083` port and the `console-nginx.conf` mount of the `proxy` service in [docker-compose.yml](./docker-compose.yml),
2. set up TLS termination for the console domain, see [ssl-console-proxy.conf](./ssl-console-proxy.conf),
3. optionally set `SESSION_COOKIE_DOMAIN=.company.com` in `.prod.env`, so users signed in to the console are also signed in to
   the dashboard (e.g. for "Open in dashboard" links). Session cookie is then sent to all subdomains of `company.com`.

## Running telemetry stack

Running telemetry is optional and it is disabled by default. Mergimaps supports OpenTelemetry standard. Check [README](/deployment/common/README.md) for example of how to run telemetry stack locally.

To enable telemetry in Mergin Maps, please set `OTEL_ENABLED=1` in `.prod.env`. In case of custom telemetry deployment also check [.otel.env](deployment/common/telemetry/.otel.env) file for more details on how to send data to your telemetry stack.