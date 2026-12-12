# HiiiFi Sign Up

A visitor can choose an editable username suggested from their names, prove email ownership, set a password and save three distinct private answers. On success show confirmation and the Sign In placeholder. No login session is created.

The server owns validation and uniqueness. Name fields allow 1–60 trimmed characters, usernames 3–32 ASCII letters, digits or underscores, emails up to 254 characters. Use 8–128 characters with upper and lower case, a number and a symbol for passwords. Answers are trimmed and limited to 128 characters. Never echo secrets in errors.

Allow one code per minute, at most five sends per address and twenty per source IP per rolling hour. A code lasts five minutes and permits five mistakes. A verified email grants a single-use 15-minute registration token. A replacement cancels prior credentials. The browser forgets the token on email edits or reload.

No sign-in, recovery, social authentication or messaging.
