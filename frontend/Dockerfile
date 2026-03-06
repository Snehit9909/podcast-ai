# Use a Node.js base image
FROM node:18-alpine

# Set the working directory
WORKDIR /app

# Copy the frontend code
COPY . .

# Install dependencies
RUN npm install

# Build arguments
ARG VITE_WEBSOCKET_URL
ENV VITE_WEBSOCKET_URL=$VITE_WEBSOCKET_URL

# Build the frontend
RUN npm run build

# Install a lightweight web server
RUN npm install -g serve

# Expose the frontend port
EXPOSE 3000

# Command to serve the frontend
CMD ["serve", "-s", "dist", "-l", "3000"]