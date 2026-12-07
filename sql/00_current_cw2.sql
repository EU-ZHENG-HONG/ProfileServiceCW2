-- Fresh-install CW2 schema and public catalogue data.
-- Generated from the working database; contains NO profile/preference/log rows.
-- Create a separate, empty ProfileServiceDB_New database and select it in SSMS.
-- Do NOT execute against the existing coursework database. No DROP statements.
-- All setup runs as one guarded transaction. Sequence starts fresh because no
-- existing user IDs are copied. SQL logins and permissions are provisioned separately.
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
    [ActivityID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [ActivityName] varchar(50) COLLATE [Chinese_PRC_CI_AS] NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[PRIVACY_CATEGORY] (
    [CategoryID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [CategoryName] varchar(50) COLLATE [Chinese_PRC_CI_AS] NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[PRIVACY_LEVEL] (
    [PrivacyLevelID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [LevelName] varchar(30) COLLATE [Chinese_PRC_CI_AS] NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER] (
    [UserID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [Username] varchar(50) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [Location] varchar(100) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [Role] varchar(20) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [Email] varchar(254) COLLATE [Chinese_PRC_CI_AS] NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER_ACTIVITY] (
    [UserID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [ActivityID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER_LOG] (
    [LogID] int IDENTITY(1,1) NOT NULL,
    [UserID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [Username] varchar(50) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [Location] varchar(100) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [Role] varchar(20) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [CreatedAt] datetime2(7) NULL CONSTRAINT [DF__USER_LOG__Create__0E6E26BF] DEFAULT (sysdatetime())
);';

    EXEC sys.sp_executesql N'CREATE TABLE [CW2].[USER_PRIVACY] (
    [UserID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [CategoryID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL,
    [PrivacyLevelID] varchar(10) COLLATE [Chinese_PRC_CI_AS] NOT NULL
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
    COMMIT TRANSACTION;
    PRINT 'CW2 setup complete. Create profiles through the authenticated API.';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
