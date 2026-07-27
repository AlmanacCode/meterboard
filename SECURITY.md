# Security policy

Report vulnerabilities privately to the repository maintainers through GitHub Security Advisories. Do not open public issues containing credentials or exploit details.

Meterboard stores third-party credentials. Production operators must use a random 32-byte base64 `CREDENTIAL_ENCRYPTION_KEY`, TLS, WorkOS authentication, Supabase Row Level Security, and isolated provider keys with the minimum documented permissions. Secrets must not be placed in Vercel public environment variables or committed files.
