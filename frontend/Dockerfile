FROM node:24-bookworm-slim AS development
WORKDIR /home/node
USER node
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

FROM nginx:stable-alpine AS demo
COPY nginx.demo.conf /etc/nginx/conf.d/default.conf
COPY --from=development /home/node/dist /usr/share/nginx/html
