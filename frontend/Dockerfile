FROM node:18-alpine

WORKDIR /app

# Copy package files from frontend context
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci

# Copy the rest of the frontend source
COPY frontend/ .

# Ensure vite binds to 0.0.0.0
# We can do this either by modifying vite.config.ts or passing --host
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]
