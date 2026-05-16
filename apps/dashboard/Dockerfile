FROM node:20-slim
WORKDIR /app
COPY apps/dashboard/package.json apps/dashboard/package.json
COPY apps/dashboard/tsconfig.json apps/dashboard/tsconfig.json
COPY apps/dashboard/vite.config.ts apps/dashboard/vite.config.ts
COPY apps/dashboard/tailwind.config.js apps/dashboard/tailwind.config.js
COPY apps/dashboard/postcss.config.js apps/dashboard/postcss.config.js
COPY apps/dashboard/index.html apps/dashboard/index.html
COPY apps/dashboard/src apps/dashboard/src
WORKDIR /app/apps/dashboard
RUN npm install
CMD ["npm", "run", "dev"]
