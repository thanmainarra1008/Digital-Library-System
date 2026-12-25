-- Optional test member for local classroom testing only.
-- Change the sample password hash before using real authentication.
USE digital_library;
INSERT INTO USER_ACCOUNT(username, email, password_hash, role)
VALUES ('demo_member', 'demo@example.test', 'NOT_A_REAL_PASSWORD_HASH', 'MEMBER');
SET @demo_user_id = LAST_INSERT_ID();
INSERT INTO MEMBER(user_id, full_name, phone)
VALUES (@demo_user_id, 'Demo Member', NULL);
