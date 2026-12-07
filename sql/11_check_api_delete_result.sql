-- Use the UserID shown by the BEFORE-deletion query.
-- Grace's currently observed UserID is P000000001. Change it here if needed.
USE [ProfileServiceDB_New];
GO

DECLARE @ProfileID VARCHAR(10) = 'P000000001';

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
