FROM node:22-slim AS web
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY index.html main.tsx Portrait.tsx style.css tsconfig.json ./
COPY public ./public
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m nexus && chown nexus /app
COPY nexus ./nexus
COPY --from=web /app/dist ./dist
USER nexus
EXPOSE 8021
CMD ["sh","-c","exec uvicorn nexus.api:app --host 0.0.0.0 --port ${PORT:-8021}"]
