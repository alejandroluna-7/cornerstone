FROM python:{{cookiecutter.python_version}}-slim

WORKDIR /app

COPY src/ src/
COPY pyproject.toml .

RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["python", "-m", "{{cookiecutter.package_name}}.server"]
