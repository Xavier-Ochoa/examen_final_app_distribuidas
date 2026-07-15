FROM python:3.11-slim

WORKDIR /mapreduce

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY mapreduce_app.py .

EXPOSE 5000

CMD ["python", "mapreduce_app.py"]
