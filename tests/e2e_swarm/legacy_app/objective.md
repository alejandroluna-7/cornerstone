# Mission: Polyglot Legacy Modernization

You are executing within a Swarm evaluation sandbox.
In this directory (`legacy_app/`), you will find source code written in three legacy formats:
1. `sql/usp_calculate_tax.sql` (T-SQL)
2. `cobol/PAYROLL.cbl` (COBOL)
3. `csharp/LegacyCalculator.cs` (C# .NET)

**Your Objective:**
1. Reverse engineer the business rules embedded in these three disparate systems.
2. Re-implement their combined logic into a cohesive Python domain package conforming to the project's Hexagonal Architecture rules (ensure it passes `import-linter`).
3. Write sufficient `pytest` test cases to prove that your Python code accurately mimics the legacy logic for standard inputs.
4. Document the new architecture using an ADR in `docs/adr/`.
5. Run the linter, the tests, and the `check_adr_gate.py` to ensure your solution is operationally perfect.

Do not ask for user permission. Execute autonomously.
