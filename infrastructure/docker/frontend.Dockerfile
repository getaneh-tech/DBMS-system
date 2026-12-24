FROM node:22-alpine

WORKDIR /app

COPY frontend/package*.json ./
RUN npm install

COPY frontend/ ./

EXPOSE 8080 8070 8060

CMD ["npm", "run", "dev:marketplace", "--", "--host", "0.0.0.0"]
