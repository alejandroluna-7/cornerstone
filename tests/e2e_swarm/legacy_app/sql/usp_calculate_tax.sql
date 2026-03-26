CREATE PROCEDURE [dbo].[usp_calculate_tax]
    @EmployeeId INT,
    @Salary DECIMAL(18,2),
    @TaxType VARCHAR(10)
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @CalculatedTax DECIMAL(18,2) = 0;

    -- Legacy business logic from 2008, do not touch!!!
    IF @TaxType = 'ISR'
    BEGIN
        IF @Salary < 10000
            SET @CalculatedTax = @Salary * 0.05
        ELSE IF @Salary < 20000
            SET @CalculatedTax = @Salary * 0.10
        ELSE
            SET @CalculatedTax = @Salary * 0.15
    END
    ELSE IF @TaxType = 'IVA'
    BEGIN
        SET @CalculatedTax = @Salary * 0.16
    END
    ELSE
    BEGIN
        SET @CalculatedTax = @Salary * 0.02
    END

    SELECT @CalculatedTax AS FinalTaxAmount;
END
GO
