-- Trusted local setup: run after Tim creates his profile through POST /profiles.
-- The API reads this stored role; it does not hardcode administrator emails.
USE [ProfileServiceDB_New];
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;

IF NOT EXISTS (
    SELECT 1 FROM CW2.[USER] WHERE Email = 'tim@plymouth.ac.uk'
)
    THROW 51012, 'Create Tim''s profile through POST /profiles first.', 1;

BEGIN TRANSACTION;
UPDATE CW2.[USER]
SET Role = 'Admin'
WHERE Email = 'tim@plymouth.ac.uk';

SELECT UserID, Username, Email, Location, Role
FROM CW2.[USER]
WHERE Email = 'tim@plymouth.ac.uk';
COMMIT TRANSACTION;
