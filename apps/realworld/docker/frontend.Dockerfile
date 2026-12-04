# Builds the React app with the API URL baked in, then serves it with nginx.
FROM node:18-alpine AS build
WORKDIR /src
COPY frontend/package.json frontend/yarn.lock ./
ENV CYPRESS_INSTALL_BINARY=0
RUN yarn install --frozen-lockfile --network-timeout 600000
COPY frontend/ ./
# Relative URL: the browser calls /api on the same host, and nginx forwards it to the backend.
ARG REACT_APP_BACKEND_URL=/api
ENV REACT_APP_BACKEND_URL=$REACT_APP_BACKEND_URL
RUN yarn build

FROM nginx:1.27-alpine
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/build /usr/share/nginx/html
