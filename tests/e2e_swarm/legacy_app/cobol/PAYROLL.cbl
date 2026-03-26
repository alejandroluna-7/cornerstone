       IDENTIFICATION DIVISION.
       PROGRAM-ID. PAYROLL-CALC.
       AUTHOR. SYSTEM-ADMIN.

       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  EMP-RECORD.
           05  EMP-ID          PIC 9(5).
           05  EMP-DEPT        PIC X(10).
           05  BASE-SALARY     PIC 9(7)V99.
           05  BONUS-RATING    PIC 9(1).

       01  CALCULATED-VARS.
           05  TOTAL-PAY       PIC 9(8)V99.

       PROCEDURE DIVISION.
       BEGIN-PROC.
           MOVE 10050 TO EMP-ID.
           MOVE 'HR' TO EMP-DEPT.
           MOVE 15000.00 TO BASE-SALARY.
           MOVE 4 TO BONUS-RATING.

           IF BONUS-RATING > 3
               COMPUTE TOTAL-PAY = BASE-SALARY + (BASE-SALARY * 0.15)
           ELSE
               COMPUTE TOTAL-PAY = BASE-SALARY + (BASE-SALARY * 0.05)
           END-IF.

           DISPLAY 'Processing Employee: ' EMP-ID.
           DISPLAY 'Final Payroll Output: ' TOTAL-PAY.

           STOP RUN.
