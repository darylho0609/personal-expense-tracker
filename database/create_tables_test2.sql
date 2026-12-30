USE PersonalExpenseTracker

CREATE TABLE TestTransactions (
    TransactionID INT IDENTITY(1,1) PRIMARY KEY,
    TransactionType VARCHAR(10) NOT NULL,
    Category VARCHAR(50) NOT NULL,
    Amount DECIMAL(12,2) NOT NULL,
    TransactionDate DATE NOT NULL,
    Description VARCHAR(255) NULL
);

SELECT *
FROM TestTransactions;

SELECT *
FROM TestTransactions
ORDER BY TransactionID DESC;

SELECT COLUMN_NAME
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'Transactions';