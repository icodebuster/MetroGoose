# Build the static app, then serve it with nginx. nginx sends /api to the backend named by API_UPSTREAM.
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
# The official image runs envsubst over /etc/nginx/templates/*.template at start-up.
ENV API_UPSTREAM=http://backend:8000
ENV NGINX_ENVSUBST_FILTER=API_UPSTREAM
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
