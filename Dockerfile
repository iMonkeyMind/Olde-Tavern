FROM python:3.12-slim
WORKDIR /app
COPY . /app
ENV HOST=0.0.0.0 PORT=8642
EXPOSE 8642
CMD ["python3", "app.py"]
