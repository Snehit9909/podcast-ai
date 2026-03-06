# Use a base image with the specified Python version
ARG PYTHON_VERSION=3.12-slim
FROM python:${PYTHON_VERSION}

# Set the working directory
WORKDIR /app

# Copy the backend code
COPY . .

# Upgrade pip
RUN pip install --upgrade pip

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Expose the backend port
EXPOSE 8001

# Command to run the backend
CMD ["python", "main.py"]