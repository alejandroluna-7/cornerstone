FROM python:{{ cookiecutter.python_version }}-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "{{cookiecutter.package_name}}.adapters.inbound.api:app", "--host", "0.0.0.0", "--port", "8000"]
