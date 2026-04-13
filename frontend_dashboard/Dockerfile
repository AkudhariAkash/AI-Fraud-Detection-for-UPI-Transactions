FROM node:20-alpine AS deps

WORKDIR /app
COPY frontend_dashboard/package*.json ./
RUN npm ci

FROM node:20-alpine AS builder

WORKDIR /app
ARG NEXT_PUBLIC_GRAFANA_URL
ENV NEXT_PUBLIC_GRAFANA_URL=${NEXT_PUBLIC_GRAFANA_URL}
COPY --from=deps /app/node_modules ./node_modules
COPY frontend_dashboard ./
RUN npm run build

FROM node:20-alpine AS runner

WORKDIR /app
ENV NODE_ENV=production
ENV PORT=5173

COPY --from=builder /app ./

EXPOSE 5173

CMD ["npm", "run", "start", "--", "--hostname", "0.0.0.0", "--port", "5173"]
