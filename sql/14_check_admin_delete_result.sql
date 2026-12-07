-- Replace NULL below with the quoted TestedUserID from the BEFORE result.
-- Example only: DECLARE @ProfileID VARCHAR(10) = 'P000000004';
USE [ProfileServiceDB_New];
GO

DECLARE @ProfileID VARCHAR(10) = NULL;

IF @ProfileID IS NULL OR LEN(@ProfileID) = 0
    THROW 51014, 'Set @ProfileID to the exact TestedUserID from script 13 first.', 1;

SELECT
    @ProfileID AS TestedUserID,
    (SELECT COUNT(*) FROM CW2.[USER] WHERE UserID = @ProfileID) AS UserRows,
    (SELECT COUNT(*) FROM CW2.USER_ACTIVITY WHERE UserID = @ProfileID) AS ActivityRows,
    (SELECT COUNT(*) FROM CW2.USER_PRIVACY WHERE UserID = @ProfileID) AS PrivacyRows,
    (SELECT COUNT(*) FROM CW2.USER_LOG WHERE UserID = @ProfileID) AS LogRows;
