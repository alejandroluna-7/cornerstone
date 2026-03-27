import subprocess

files = [
    "{{cookiecutter.project_slug}}/tools/software/discovery/call_tree.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/cluster_deps.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/code_indexer.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/decision_extractor.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/dedup_minhash.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/dll_unpacker.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/kedro_lineage_builder.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/language_detector.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/reporter.py",
    "{{cookiecutter.project_slug}}/tools/software/discovery/structure_mapper.py",
]

for f in files:
    subprocess.run(
        [
            "conda",
            "run",
            "-n",
            "cornerstone",
            "flake8",
            "--max-cognitive-complexity=11",
            f,
        ]
    )
