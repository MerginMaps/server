FROM node:22-alpine AS builder
# build console app - it uses the libs (lib, console-lib), so they are built first
COPY . /mergin/web-app
WORKDIR /mergin/web-app
RUN yarn install --frozen-lockfile
# console links only its libs, console-lib is left out of the main image (.dockerignore)
RUN yarn link:dependencies:console
RUN yarn build:all:console

FROM nginx/nginx-unprivileged:1.30
WORKDIR /usr/share/nginx/html
# console app
COPY --from=builder /mergin/web-app/packages/console-app/dist ./app
# basic nginx config to serve static files
COPY ./nginx.console.proxy.conf /etc/nginx/conf.d/default.conf
EXPOSE 8080
ENTRYPOINT ["nginx", "-g", "daemon off;"]
