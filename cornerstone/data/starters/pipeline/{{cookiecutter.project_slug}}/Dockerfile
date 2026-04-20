FROM python:{{cookiecutter.python_version}}-slim

WORKDIR /app

# Install Kedro project
COPY src/ src/
COPY conf/ conf/
COPY pyproject.toml .

RUN pip install --no-cache-dir -e .

# Kedro needs the project path set
ENV KEDRO_PROJECT_PATH=/app

EXPOSE 8000

CMD ["python", "-m", "{{cookiecutter.package_name}}.server"]
