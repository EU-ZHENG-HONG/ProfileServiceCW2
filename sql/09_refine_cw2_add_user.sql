USE [ProfileServiceDB_New];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

CREATE OR ALTER PROCEDURE CW2.AddUser
    @UserID VARCHAR(10) = NULL,
    @Username VARCHAR(50) = NULL,
    @Location VARCHAR(100) = 'Not set',
    @Role VARCHAR(20) = 'Member',
    @Email VARCHAR(254) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    SET ANSI_PADDING ON;
    SET ANSI_WARNINGS ON;
    SET ARITHABORT ON;
    SET CONCAT_NULL_YIELDS_NULL ON;
    SET NUMERIC_ROUNDABORT OFF;

    SET @Username = LTRIM(RTRIM(@Username));
    SET @Email = NULLIF(LOWER(LTRIM(RTRIM(@Email))), '');

    IF NULLIF(@Username, '') IS NULL
        THROW 50001, 'Username is required.', 1;

    IF @Role IS NULL OR @Role NOT IN ('Member', 'Admin')
        THROW 50002, 'Role must be Member or Admin.', 1;

    IF @UserID IS NULL
    BEGIN
        DECLARE @NextID INT;
        SET @NextID = NEXT VALUE FOR CW2.ProfileUserIdSeq;
        SET @UserID = 'P' + RIGHT(
            '000000000' + CONVERT(VARCHAR(9), @NextID), 9
        );
    END;

    INSERT INTO CW2.[USER]
        (UserID, Username, Location, Role, Email)
    VALUES
        (@UserID, @Username, @Location, @Role, @Email);

    SELECT UserID, Username, Email, Location, Role
    FROM CW2.[USER]
    WHERE UserID = @UserID;
END;
GO
