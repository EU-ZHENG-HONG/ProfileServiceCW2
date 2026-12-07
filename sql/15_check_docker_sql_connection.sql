-- Read-only deployment setup information. Makes no database/server changes.
USE [ProfileServiceDB_New];
GO

SELECT
    CONVERT(INT, SERVERPROPERTY('IsIntegratedSecurityOnly')) AS WindowsAuthenticationOnly,
    CONVERT(NVARCHAR(128), SERVERPROPERTY('InstanceName')) AS InstanceName;

SELECT ip_address, port, type_desc, state_desc
FROM sys.dm_tcp_listener_states
WHERE type_desc = 'TSQL';
