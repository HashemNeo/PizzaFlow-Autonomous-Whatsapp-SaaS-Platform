FROM node:18-alpine AS builder

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json ./
RUN npm ci --only=production

# Copy source code
COPY . .

# Build the application
RUN npm run build

# Production image
FROM nginx:alpine
COPY --from=builder /app/.next/standalone /usr/share/nginx/html
COPY --from=builder /app/.next/static /usr/share/nginx/html/static
COPY --from=builder /app/next.config.mjs /usr/share/nginx/html/
COPY --from=builder /app/next.config.js /usr/share/nginx/html/
COPY --from=builder /app/public /usr/share/nginx/html/public

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:3000 || exit 1

# Run nginx
CMD ["nginx", "-g", "daemon off;"]