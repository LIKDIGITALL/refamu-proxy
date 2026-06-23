FROM node:22-alpine AS base

# Install dependencies (needed for production)
FROM base AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts

FROM base AS builder
WORKDIR /app
ARG NEXT_PUBLIC_API_URL=http://refamu-proxy:5001
ARG MQ_CONSUMER_URL=http://refamu-rmq-consumer:8081
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ENV MQ_CONSUMER_URL=$MQ_CONSUMER_URL
ENV NEXT_TELEMETRY_DISABLED=1

COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM base AS runner
WORKDIR /app
ENV NODE_ENV=production
ARG NEXT_PUBLIC_API_URL=http://refamu-proxy:5001
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ARG MQ_CONSUMER_URL=http://refamu-rmq-consumer:8081
ENV MQ_CONSUMER_URL=$MQ_CONSUMER_URL
ENV NEXT_TELEMETRY_DISABLED=1

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder --chown=nextjs:nodejs /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
RUN mkdir -p .next/cache && chown -R nextjs:nodejs .next

USER nextjs

EXPOSE 3000
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
