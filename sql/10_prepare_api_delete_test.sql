-- Run before DELETE /profiles/me. This adds test activity/privacy links.
USE [ProfileServiceDB_New];
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @ProfileID VARCHAR(10);
SELECT @ProfileID = UserID
FROM CW2.[USER]
WHERE Email = 'grace@plymouth.ac.uk';

IF @ProfileID IS NULL
    THROW 51010, 'Create Grace''s profile through the API first.', 1;

BEGIN TRANSACTION;

IF NOT EXISTS (
    SELECT 1 FROM CW2.USER_ACTIVITY
    WHERE UserID = @ProfileID AND ActivityID = 'A01'
)
BEGIN
    INSERT INTO CW2.USER_ACTIVITY (UserID, ActivityID)
    VALUES (@ProfileID, 'A01');
END;

IF NOT EXISTS (
    SELECT 1 FROM CW2.USER_PRIVACY
    WHERE UserID = @ProfileID AND CategoryID = 'C01'
)
BEGIN
    INSERT INTO CW2.USER_PRIVACY
        (UserID, CategoryID, PrivacyLevelID)
    VALUES (@ProfileID, 'C01', 'P02');
END;

COMMIT TRANSACTION;

SELECT
    @ProfileID AS TestedUserID,
    (SELECT COUNT(*) FROM CW2.[USER]
        WHERE UserID = @ProfileID) AS UserRows,
    (SELECT COUNT(*) FROM CW2.USER_ACTIVITY
        WHERE UserID = @ProfileID) AS ActivityRows,
    (SELECT COUNT(*) FROM CW2.USER_PRIVACY
        WHERE UserID = @ProfileID) AS PrivacyRows,
    (SELECT COUNT(*) FROM CW2.USER_LOG
        WHERE UserID = @ProfileID) AS LogRows;
