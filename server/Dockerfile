FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev
COPY src ./src
COPY data ./data
# Maintenance scripts (e.g. regenerate-routes.mjs after a network change),
# so they can be run in place: docker exec mapping-api node scripts/<name>.mjs
COPY scripts ./scripts
EXPOSE 4000
CMD ["node", "src/index.js"]
