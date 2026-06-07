# Use an official Node runtime as a parent image
FROM node:20-alpine

# Set the working directory in the container
WORKDIR /workspace

# Copy package dependencies
COPY package*.json /workspace/

# Install dependencies
RUN npm install

# Copy the rest of the application code
COPY . /workspace/

# Expose the Vite dev server port
EXPOSE 5173

# Run Vite development server exposing host so it can be accessed from outside container
CMD ["npm", "run", "dev", "--", "--host"]
