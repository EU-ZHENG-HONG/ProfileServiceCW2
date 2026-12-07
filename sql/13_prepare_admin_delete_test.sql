-- Before the administrator deletes Ada's profile through Swagger.
USE [ProfileServiceDB_New];
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;
SET ARITHABORT ON;

DECLARE @ProfileID VARCHAR(10);
SELECT @ProfileID = UserID FROM CW2.[USER]
WHERE Email = 'ada@plymouth.ac.uk';

IF @ProfileID IS NULL
    THROW 51013, 'Create Ada''s profile through POST /profiles first.', 1;

BEGIN TRANSACTION;
IF NOT EXISTS (
    SELECT 1 FROM CW2.USER_ACTIVITY
    WHERE UserID = @ProfileID AND ActivityID = 'A01'
)
    INSERT INTO CW2.USER_ACTIVITY (UserID, ActivityID) VALUES (@ProfileID, 'A01');

IF NOT EXISTS (
    SELECT 1 FROM CW2.USER_PRIVACY
    WHERE UserID = @ProfileID AND CategoryID = 'C01'
)
    INSERT INTO CW2.USER_PRIVACY (UserID, CategoryID, PrivacyLevelID)
    VALUES (@ProfileID, 'C01', 'P02');
COMMIT TRANSACTION;

-- Keep this result. Use the SAME TestedUserID in the DELETE URL and script 14.
SELECT
    @ProfileID AS TestedUserID,
    (SELECT COUNT(*) FROM CW2.[USER] WHERE UserID = @ProfileID) AS UserRows,
    (SELECT COUNT(*) FROM CW2.USER_ACTIVITY WHERE UserID = @ProfileID) AS ActivityRows,
    (SELECT COUNT(*) FROM CW2.USER_PRIVACY WHERE UserID = @ProfileID) AS PrivacyRows,
    (SELECT COUNT(*) FROM CW2.USER_LOG WHERE UserID = @ProfileID) AS LogRows;
