FROM node:26-bookworm-slim AS build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
ENV VITE_API_BASE_URL=/
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY --from=build /app/frontend/dist ./dist
COPY backend/novarithm ./novarithm
COPY cloud/server.py ./server.py
RUN chmod -R a+rX /app && chmod a+x /app
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=10000
EXPOSE 10000
CMD ["python", "-B", "server.py"]
