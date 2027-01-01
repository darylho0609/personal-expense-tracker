USE PersonalExpenseTracker

CREATE TABLE Transactions (
	TransactionID	INT IDENTITY(1,1)	PRIMARY KEY,
	TransactionType	VARCHAR(10)			NOT NULL,
	Category		VARCHAR(50)			NOT NULL,
	Amount			DECIMAL(12,2)		NOT NULL,
	TransactionDate	DATE				NOT NULL,
	Description		VARCHAR(255)		NULL
);

INSERT INTO Transactions (TransactionType, Category, Amount, TransactionDate, Description)
VALUES 
	('Income', 'Allowance', 1000.00, '2026-12-28', 'Monthly allowance'),
	('Expense', 'Food', 25.50, '2026-12-28', 'Lunch');

DBCC CHECKIDENT ('Transactions', RESEED, 0);

DELETE FROM Transactions;

SELECT * FROM Transactions;

SELECT Category, Amount FROM Transactions;

SELECT * 
FROM Transactions
WHERE Category = 'Food';

SELECT *
FROM Transactions
WHERE TransactionType = 'Income';

UPDATE Transactions
SET Category = 'Beverage'
WHERE TransactionID = 2;

SELECT *
FROM Transactions
ORDER BY Amount ASC;

SELECT *
FROM Transactions
ORDER BY TransactionID DESC;

SELECT SUM(Amount) AS TotalIncome
FROM Transactions
WHERE TransactionType = 'Income'

SELECT SUM(Amount) AS TotalExpenses
FROM Transactions
WHERE TransactionType = 'Expense'

SELECT COUNT(*) AS TotalExpenseCount
FROM Transactions
WHERE TransactionType = 'Expense'

INSERT INTO Transactions (TransactionType, Category, Amount, TransactionDate, Description)
VALUES
    ('Income', 'Allowance', 1000.00, '2026-12-01', 'Monthly allowance'),
    ('Income', 'Scholarship', 500.00, '2026-12-03', 'Scholarship payment'),
    ('Income', 'Salary', 800.00, '2026-12-05', 'Part-time salary'),

    ('Expense', 'Food', 15.50, '2026-12-06', 'Breakfast'),
    ('Expense', 'Food', 28.00, '2026-12-07', 'Lunch'),
    ('Expense', 'Food', 35.00, '2026-12-08', 'Dinner'),

    ('Expense', 'Transportation', 12.00, '2026-12-09', 'Bus fare'),
    ('Expense', 'Transportation', 25.00, '2026-12-10', 'Grab'),

    ('Expense', 'Education', 80.00, '2026-12-11', 'Textbooks'),
    ('Expense', 'Entertainment', 45.00, '2026-12-12', 'Movie ticket');

SELECT SUM(Amount) AS TotalExpense
FROM Transactions
WHERE TransactionType = 'Expense';

SELECT 
    Category, 
    SUM(Amount) AS TotalExpenseForEachCategory
FROM Transactions
WHERE TransactionType = 'Expense'
GROUP BY Category;

SELECT
    Category,
    COUNT(*) AS TotalTransaction
FROM Transactions
GROUP BY Category;

SELECT
    Category,
    CAST(AVG(Amount) AS DECIMAL(10, 2)) AS AverageSpending
FROM Transactions
WHERE TransactionType = 'Expense'
GROUP BY Category;

SELECT
    Category,
    SUM(Amount) AS TotalIncome
FROM Transactions
WHERE TransactionType = 'Income'
GROUP BY Category;

SELECT Amount, TransactionType, Description
FROM Transactions
WHERE TransactionType = 'Expense'
ORDER BY Amount DESC;

SELECT TOP 1
    Category, 
    Description,
    Amount AS HighestExpense
FROM Transactions
WHERE TransactionType = 'Expense'
ORDER BY Amount DESC;

SELECT 
    Category,
    SUM(Amount) AS TotalExpenseForEachCategory
FROM Transactions
WHERE TransactionType = 'Expense'
GROUP BY Category
ORDER BY TotalExpenseForEachCategory DESC;

SELECT *
FROM Transactions
WHERE TransactionDate BETWEEN '2026-12-01' AND '2026-12-10';

SELECT
    SUM(CASE WHEN TransactionType = 'Income' THEN Amount ELSE 0 END) AS TotalIncome,
    SUM(CASE WHEN TransactionType = 'Expense' THEN Amount ELSE 0 END) AS TotalExpense,
    SUM(CASE WHEN TransactionType = 'Income' THEN Amount ELSE -Amount END) AS NetBalance
FROM Transactions;

SELECT 
    Category,
    SUM(Amount) AS TotalExpenseForEachCategory
FROM Transactions
WHERE TransactionType = 'Expense'
GROUP BY Category
HAVING SUM(Amount) > 50
ORDER BY TotalExpenseForEachCategory DESC

SELECT *
FROM Transactions
ORDER BY TransactionID DESC;

SELECT *
FROM dbo.Transactions
WHERE TransactionDate = CAST(GETDATE() AS DATE)
ORDER BY TransactionID DESC;





SELECT Description, Amount, Category
FROM Transactions
WHERE TransactionType = 'Expense'
    AND Amount > 100
ORDER BY Amount DESC

SELECT Category, SUM(Amount) AS TotalExpense
FROM Transactions
WHERE TransactionType = 'Expense'
GROUP BY Category
HAVING SUM(Amount) > 500
ORDER BY TotalExpense DESC


UPDATE Transactions
SET Category = 'Food'
WHERE TransactionID = 25

SELECT 
    Transactions.TransactionID, Transactions.Description, Transactions.Amount, Transactions.AccountID, Accounts.AccountID, Accounts.AccountName
FROM Transactions
LEFT JOIN Accounts
    ON Transactions.AccountID = Accounts.AccountID

SELECT
    Accounts.AccountName,
    Accounts.OpeningBalance,
    COALESCE(SUM(CASE WHEN TransactionType = 'Income' THEN Amount ELSE 0 END), 0) AS TotalIncome,
    COALESCE(SUM(CASE WHEN TransactionType = 'Expense' THEN Amount ELSE 0 END), 0) AS TotalExpense,
    OpeningBalance + COALESCE(SUM(CASE WHEN AccountType = 'Income' THEN Amount ELSE 0 END), 0) - COALESCE(SUM(CASE WHEN AccountType = 'Expense' THEN Amount ELSE 0 END), 0) AS CurrentBalance
FROM Accounts
LEFT JOIN Transactions
    ON Accounts.AccountID = Transactions.AccountID
GROUP BY
    Accounts.AccountID,
    Accounts.AccountName,
    Accounts.OpeningBalance;





SELECT
    Description,
    TransactionDate,
    Amount,
    Category
FROM Transactions
WHERE TransactionType = 'Expense'
    AND Amount > 50
    AND TransactionDate >= '2026-12-01'
    AND TransactionDate < '2027-01-01'
ORDER BY TransactionDate DESC

SELECT
    EXTRACT(YEAR FROM TransactionDate) AS Year,
    EXTRACT(MONTH FROM TransactionDate) AS Month,
    SUM(CASE WHEN TransactionType = 'Income' THEN Amount ELSE 0 END) AS TotalIncome,
    SUM(CASE WHEN TransactionType = 'Expense' THEN Amount ELSE 0 END) AS TotalExpense
FROM Transactions
GROUP BY
    EXTRACT(YEAR FROM TransactionDate),
    EXTRACT(MONTH FROM TransactionDate)
ORDER BY Year, Month

SELECT
    AccountName,
    COUNT(Transactions.TransactionID) AS TransactionCount
FROM Accounts
LEFT JOIN Transactions
    ON Accounts.AccountID = Transactions.AccountID
GROUP BY 
    Accounts.AccountID
    Accounts.AccountName
ORDER BY TransactionCount DESC

DELETE FROM Transactions
WHERE TransactionID = 30

SELECT
    Accounts.AccountName,
    SUM(Transactions.Amount) AS TotalExpense
FROM Accounts
LEFT JOIN Transactions
    ON Accounts.AccountID = Transactions.AccountID
WHERE Transactions.TransactionType = 'Expense'
GROUP BY
    Accounts.AccountID
    Accounts.AccountName
HAVING SUM(Transactions.Amount) > 1000
ORDER BY TotalExpense DESC


