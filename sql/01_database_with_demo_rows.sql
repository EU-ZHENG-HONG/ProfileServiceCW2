-- ProfileService CW2: database, tables, stored objects and demonstration rows.
-- Open this file in SQL Server Management Studio and run the WHOLE file once.
-- It creates ProfileServiceDB_New if missing, then builds the CW2 schema.
-- If CW2 objects already exist, setup stops without replacing them or their data.
-- Keep the working coursework database: this script is for a fresh installation.
-- Schema, stored objects and catalogue rows come from sql/00_current_cw2.sql.
-- Profile and preference rows below are NEW DEMONSTRATION DATA, not live exports.
-- No account passwords, SQL logins, private credentials or live user data are included.
-- SQL login/TCP setup for Docker is described separately in README.md.
-- Expected rows: USER=3, ACTIVITY=5, USER_ACTIVITY=4, PRIVACY_CATEGORY=7,
-- PRIVACY_LEVEL=5, USER_PRIVACY=4, USER_LOG=3 (created by the insert trigger).

USE [master];
GO
SET IMPLICIT_TRANSACTIONS OFF;
IF @@TRANCOUNT <> 0
    THROW 51002, 'Run setup outside an existing transaction.', 1;
IF DB_ID(N'ProfileServiceDB_New') IS NULL
    EXEC(N'CREATE DATABASE [ProfileServiceDB_New];');
GO
USE [ProfileServiceDB_New];
GO
-- SSMS can continue to the next batch after an error: check again here.
IF @@TRANCOUNT <> 0
    THROW 51002, 'Run setup outside an existing transaction.', 1;
SET NOCOUNT ON;
SET XACT_ABORT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
BEGIN TRY
    IF DB_NAME() <> N'ProfileServiceDB_New'
        THROW 51000, 'Select the empty ProfileServiceDB_New database first.', 1;
    BEGIN TRANSACTION;
    IF EXISTS (SELECT 1 FROM sys.objects WHERE schema_id = SCHEMA_ID(N'CW2') AND is_ms_shipped = 0)
        THROW 51001, 'CW2 objects already exist. Nothing has been replaced.', 1;
    IF SCHEMA_ID(N'CW2') IS NULL
        EXEC(N'CREATE SCHEMA [CW2] AUTHORIZATION [dbo];');
    EXEC sys.sp_executesql N'CREATE SEQUENCE [CW2].[ProfileUserIdSeq] AS int
START WITH 1 INCREMENT BY 1
MINVALUE 1 MAXVALUE 999999999 NO CYCLE CACHE;';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[ACTIVITY] (
    [ActivityID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [ActivityName] varchar(50) COLLATE Chinese_PRC_CI_AS NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[PRIVACY_CATEGORY] (
    [CategoryID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [CategoryName] varchar(50) COLLATE Chinese_PRC_CI_AS NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[PRIVACY_LEVEL] (
    [PrivacyLevelID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [LevelName] varchar(30) COLLATE Chinese_PRC_CI_AS NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER] (
    [UserID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [Username] varchar(50) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [Location] varchar(100) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [Role] varchar(20) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [Email] varchar(254) COLLATE Chinese_PRC_CI_AS NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER_ACTIVITY] (
    [UserID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [ActivityID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER_LOG] (
    [LogID] int IDENTITY(1,1) NOT NULL,
    [UserID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [Username] varchar(50) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [Location] varchar(100) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [Role] varchar(20) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [CreatedAt] datetime2(7) NULL CONSTRAINT [DF__USER_LOG__Create__0E6E26BF] DEFAULT (sysdatetime())
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER_PRIVACY] (
    [UserID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [CategoryID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL,
    [PrivacyLevelID] varchar(10) COLLATE Chinese_PRC_CI_AS NOT NULL
);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[ACTIVITY] ADD CONSTRAINT [PK_ACTIVITY] PRIMARY KEY CLUSTERED ([ActivityID] ASC);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[PRIVACY_CATEGORY] ADD CONSTRAINT [PK_PRIVACY_CATEGORY] PRIMARY KEY CLUSTERED ([CategoryID] ASC);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[PRIVACY_LEVEL] ADD CONSTRAINT [PK_PRIVACY_LEVEL] PRIMARY KEY CLUSTERED ([PrivacyLevelID] ASC);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER] ADD CONSTRAINT [PK__USER__1788CCAC625B9B7E] PRIMARY KEY CLUSTERED ([UserID] ASC);';

    EXEC sys.sp_executesql N'CREATE UNIQUE NONCLUSTERED INDEX [UX_CW2_USER_Email] ON [CW2].[USER] ([Email] ASC) WHERE ([Email] IS NOT NULL);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_ACTIVITY] ADD CONSTRAINT [PK_USER_ACTIVITY] PRIMARY KEY CLUSTERED ([UserID] ASC, [ActivityID] ASC);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_LOG] ADD CONSTRAINT [PK__USER_LOG__5E5499A8DE1B838B] PRIMARY KEY CLUSTERED ([LogID] ASC);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_PRIVACY] ADD CONSTRAINT [PK_USER_PRIVACY] PRIMARY KEY CLUSTERED ([UserID] ASC, [CategoryID] ASC);';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_ACTIVITY] WITH CHECK ADD CONSTRAINT [FK_USER_ACTIVITY_ACTIVITY] FOREIGN KEY ([ActivityID]) REFERENCES [CW2].[ACTIVITY] ([ActivityID]) ON DELETE NO ACTION ON UPDATE NO ACTION;';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_ACTIVITY] WITH CHECK ADD CONSTRAINT [FK_USER_ACTIVITY_USER] FOREIGN KEY ([UserID]) REFERENCES [CW2].[USER] ([UserID]) ON DELETE NO ACTION ON UPDATE NO ACTION;';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_PRIVACY] WITH CHECK ADD CONSTRAINT [FK_USER_PRIVACY_CATEGORY] FOREIGN KEY ([CategoryID]) REFERENCES [CW2].[PRIVACY_CATEGORY] ([CategoryID]) ON DELETE NO ACTION ON UPDATE NO ACTION;';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_PRIVACY] WITH CHECK ADD CONSTRAINT [FK_USER_PRIVACY_LEVEL] FOREIGN KEY ([PrivacyLevelID]) REFERENCES [CW2].[PRIVACY_LEVEL] ([PrivacyLevelID]) ON DELETE NO ACTION ON UPDATE NO ACTION;';

    EXEC sys.sp_executesql N'ALTER TABLE [CW2].[USER_PRIVACY] WITH CHECK ADD CONSTRAINT [FK_USER_PRIVACY_USER] FOREIGN KEY ([UserID]) REFERENCES [CW2].[USER] ([UserID]) ON DELETE NO ACTION ON UPDATE NO ACTION;';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[ACTIVITY] ([ActivityID], [ActivityName]) VALUES (N''A01'', N''Running'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[ACTIVITY] ([ActivityID], [ActivityName]) VALUES (N''A02'', N''Hiking'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[ACTIVITY] ([ActivityID], [ActivityName]) VALUES (N''A03'', N''Cycling'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[ACTIVITY] ([ActivityID], [ActivityName]) VALUES (N''A04'', N''Swimming'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[ACTIVITY] ([ActivityID], [ActivityName]) VALUES (N''A05'', N''Driving'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_CATEGORY] ([CategoryID], [CategoryName]) VALUES (N''C01'', N''Maps'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_CATEGORY] ([CategoryID], [CategoryName]) VALUES (N''C02'', N''Lists'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_CATEGORY] ([CategoryID], [CategoryName]) VALUES (N''C03'', N''Activities'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_CATEGORY] ([CategoryID], [CategoryName]) VALUES (N''C04'', N''Completed Trails'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_CATEGORY] ([CategoryID], [CategoryName]) VALUES (N''C05'', N''Profile Visibility'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_CATEGORY] ([CategoryID], [CategoryName]) VALUES (N''C06'', N''Profile Photo'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_CATEGORY] ([CategoryID], [CategoryName]) VALUES (N''C07'', N''Location'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_LEVEL] ([PrivacyLevelID], [LevelName]) VALUES (N''P01'', N''Public'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_LEVEL] ([PrivacyLevelID], [LevelName]) VALUES (N''P02'', N''Only Me'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_LEVEL] ([PrivacyLevelID], [LevelName]) VALUES (N''P03'', N''Followers Only'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_LEVEL] ([PrivacyLevelID], [LevelName]) VALUES (N''P04'', N''Friends only'');';

    EXEC sys.sp_executesql N'INSERT INTO [CW2].[PRIVACY_LEVEL] ([PrivacyLevelID], [LevelName]) VALUES (N''P05'', N''Custom'');';

    EXEC sys.sp_executesql N'EXEC sys.sp_executesql N''
CREATE VIEW [CW2].[UserProfileView]
AS
SELECT
    U.UserID,
    U.Username,
    U.Location,
    U.Role,
    A.ActivityName
FROM CW2.[USER] AS U
LEFT JOIN CW2.USER_ACTIVITY AS UA
    ON U.UserID = UA.UserID
LEFT JOIN CW2.ACTIVITY AS A
    ON UA.ActivityID = A.ActivityID;
'';';

    EXEC sys.sp_executesql N'EXEC sys.sp_executesql N''
CREATE   PROCEDURE CW2.AddUser
    @UserID VARCHAR(10) = NULL,
    @Username VARCHAR(50) = NULL,
    @Location VARCHAR(100) = ''''Not set'''',
    @Role VARCHAR(20) = ''''Member'''',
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
    SET @Email = NULLIF(
        LOWER(LTRIM(RTRIM(@Email))), ''''''''
    );

    IF NULLIF(@Username, '''''''') IS NULL
        THROW 50001, ''''Username is required.'''', 1;

    IF @Role IS NULL OR @Role NOT IN (''''Member'''', ''''Admin'''')
        THROW 50002, ''''Role must be Member or Admin.'''', 1;

    IF @UserID IS NULL
    BEGIN
        DECLARE @NextID INT;
        SET @NextID = NEXT VALUE FOR CW2.ProfileUserIdSeq;

        SET @UserID = ''''P'''' + RIGHT(
            ''''000000000'''' + CONVERT(VARCHAR(9), @NextID),
            9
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
'';';

    EXEC sys.sp_executesql N'EXEC sys.sp_executesql N''CREATE   PROCEDURE CW2.DeleteUser
    @UserID VARCHAR(10)
AS
BEGIN
    SET XACT_ABORT ON;
    BEGIN TRANSACTION;

    DELETE FROM CW2.USER_ACTIVITY
    WHERE UserID = @UserID;

    DELETE FROM CW2.USER_PRIVACY
    WHERE UserID = @UserID;

    DELETE FROM CW2.USER_LOG
    WHERE UserID = @UserID;

    DELETE FROM CW2.[USER]
    WHERE UserID = @UserID;

    COMMIT TRANSACTION;
END;'';';

    EXEC sys.sp_executesql N'EXEC sys.sp_executesql N''CREATE PROCEDURE [CW2].[GetUserByID]
    @UserID VARCHAR(10)
AS
BEGIN
    SELECT
        UserID,
        Username,
        Location,
        Role
    FROM CW2.[USER]
    WHERE UserID = @UserID;
END;
'';';

    EXEC sys.sp_executesql N'EXEC sys.sp_executesql N''CREATE PROCEDURE [CW2].[UpdateUser]
    @UserID VARCHAR(10),
    @Username VARCHAR(50),
    @Location VARCHAR(100),
    @Role VARCHAR(20)
AS
BEGIN
    UPDATE CW2.[USER]
    SET
        Username = @Username,
        Location = @Location,
        Role = @Role
    WHERE UserID = @UserID;
END;
'';';

    EXEC sys.sp_executesql N'EXEC sys.sp_executesql N''
CREATE TRIGGER [CW2].[trg_LogNewUser]
ON [CW2].[USER]
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO CW2.USER_LOG
        (UserID, Username, Location, Role, CreatedAt)
    SELECT
        UserID,
        Username,
        Location,
        Role,
        SYSDATETIME()
    FROM inserted;
END;
'';';
    -- The following rows are demonstration data for assessment marking.
    -- They are not an export of the developer's live profiles or preferences.
    -- AddUser uses the sequence and the insert trigger creates USER_LOG rows.
    EXEC [CW2].[AddUser]
        @Username = 'Grace', @Email = 'grace@plymouth.ac.uk';
    EXEC [CW2].[AddUser]
        @Username = 'Tim', @Email = 'tim@plymouth.ac.uk', @Role = 'Admin';
    EXEC [CW2].[AddUser]
        @Username = 'Ada', @Email = 'ada@plymouth.ac.uk';

    -- Tim's Admin role is assigned by this trusted database setup script.
    -- The API continues to create Member profiles and rejects client-set roles.
    DECLARE @GraceID varchar(10), @TimID varchar(10), @AdaID varchar(10);
    SELECT @GraceID = [UserID] FROM [CW2].[USER] WHERE [Email] = 'grace@plymouth.ac.uk';
    SELECT @TimID = [UserID] FROM [CW2].[USER] WHERE [Email] = 'tim@plymouth.ac.uk';
    SELECT @AdaID = [UserID] FROM [CW2].[USER] WHERE [Email] = 'ada@plymouth.ac.uk';

    INSERT INTO [CW2].[USER_ACTIVITY] ([UserID], [ActivityID])
    VALUES (@GraceID, 'A01'), (@GraceID, 'A02'), (@TimID, 'A03'), (@AdaID, 'A04');

    INSERT INTO [CW2].[USER_PRIVACY] ([UserID], [CategoryID], [PrivacyLevelID])
    VALUES (@GraceID, 'C01', 'P02'), (@GraceID, 'C02', 'P02'),
           (@TimID, 'C01', 'P02'), (@AdaID, 'C01', 'P02');

    COMMIT TRANSACTION;
    PRINT 'CW2 setup complete: seven tables with demonstration rows.';
    PRINT 'Grace and Ada are Members. Tim is Admin for the coursework demonstration.';
    PRINT 'Use the Authenticator accounts supplied in the coursework brief.';

    SELECT 'USER' AS [TableName], COUNT_BIG(*) AS [RowCount] FROM [CW2].[USER]
    UNION ALL SELECT 'ACTIVITY', COUNT_BIG(*) FROM [CW2].[ACTIVITY]
    UNION ALL SELECT 'USER_ACTIVITY', COUNT_BIG(*) FROM [CW2].[USER_ACTIVITY]
    UNION ALL SELECT 'PRIVACY_CATEGORY', COUNT_BIG(*) FROM [CW2].[PRIVACY_CATEGORY]
    UNION ALL SELECT 'PRIVACY_LEVEL', COUNT_BIG(*) FROM [CW2].[PRIVACY_LEVEL]
    UNION ALL SELECT 'USER_PRIVACY', COUNT_BIG(*) FROM [CW2].[USER_PRIVACY]
    UNION ALL SELECT 'USER_LOG', COUNT_BIG(*) FROM [CW2].[USER_LOG];
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
