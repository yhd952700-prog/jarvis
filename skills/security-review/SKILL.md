---
name: security-review
description: "Security review checklist and patterns for adding authentication, handling user input, managing secrets, creating API endpoints, or implementing payment and sensitive features."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: e742e243f7cd73ce93a1132b435853f3d35e076c
  upstream_path: skills/security-review/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Security Review Skill

This skill ensures all code follows security best practices and identifies potential vulnerabilities.

## When to Activate

- Implementing authentication or authorization
- Handling user input or file uploads
- Creating new API endpoints
- Working with secrets or credentials
- Implementing payment features
- Storing or transmitting sensitive data
- Integrating third-party APIs

## Security Checklist

### 1. Secrets Management

#### FAIL: NEVER Do This
```typescript
const apiKey = "sk-proj-xxxxx"  // Hardcoded secret
const dbPassword = "password123" // In source code
```

#### PASS: ALWAYS Do This
```typescript
const apiKey = process.env.OPENAI_API_KEY
const dbUrl = process.env.DATABASE_URL

// Verify secrets exist
if (!apiKey) {
  throw new Error('OPENAI_API_KEY not configured')
}
```

#### Verification Steps
- [ ] No hardcoded API keys, tokens, or passwords
- [ ] All secrets in environment variables
- [ ] `.env.local` in .gitignore
- [ ] No secrets in git history (if one was committed, rotate it: rewriting history alone does not revoke it)
- [ ] Production secrets in hosting platform (Vercel, Railway)

### 2. Input Validation

#### Always Validate User Input
```typescript
import { z } from 'zod'

// Define validation schema
const CreateUserSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1).max(100),
  age: z.number().int().min(0).max(150)
})

// Validate before processing
export async function createUser(input: unknown) {
  try {
    const validated = CreateUserSchema.parse(input)
    return await db.users.create(validated)
  } catch (error) {
    if (error instanceof z.ZodError) {
      return { success: false, errors: error.issues }
    }
    throw error
  }
}
```

#### File Upload Validation

The browser-reported MIME type (`file.type`) and file name are chosen by the
client and trivially spoofed. Use them only as a UX pre-check; the authoritative
check runs on the server against the file content.

```typescript
// Server side, after receiving the upload
import { fileTypeFromBuffer } from 'file-type'
import sharp from 'sharp'

const MAX_SIZE = 5 * 1024 * 1024 // 5MB
const ALLOWED_MIME = new Set(['image/jpeg', 'image/png', 'image/gif'])

async function validateFileUpload(buf: Buffer): Promise<{ ext: string; data: Buffer }> {
  if (buf.length > MAX_SIZE) {
    throw new Error('File too large (max 5MB)')
  }

  // Detect the real type from the content (magic bytes), not from the client
  const detected = await fileTypeFromBuffer(buf)
  if (!detected || !ALLOWED_MIME.has(detected.mime)) {
    throw new Error('Invalid file type')
  }

  // Magic bytes are only a first filter: a non-image with a valid signature
  // passes. Decode the whole image (sharp throws on invalid data; metadata()
  // reads only the header) and re-encode it, which also drops metadata and
  // trailing bytes. Store the re-encoded buffer, never the original upload.
  // limitInputPixels rejects images whose header declares huge dimensions
  // (pixel flood: a small file that decodes to gigabytes of memory).
  // animated: true keeps every GIF frame (by default only the first is read);
  // the pixel limit then applies to all frames together.
  // autoOrient() applies the EXIF orientation before re-encoding drops the tag.
  const format = detected.mime.slice('image/'.length) as 'jpeg' | 'png' | 'gif'
  const data = await sharp(buf, { limitInputPixels: 4096 * 4096, animated: true })
    .autoOrient()
    .toFormat(format)
    .toBuffer()

  // Store under a server-generated name with this extension;
  // never reuse the client-supplied file name or extension
  return { ext: detected.ext, data }
}
```

Also enforce the size limit at the proxy/framework body limit, so oversized
uploads are rejected before they are buffered. Store uploads outside the web
root (or serve them from a separate domain), and serve them with the
`Content-Type` of the detected type and `X-Content-Type-Options: nosniff`.

#### Verification Steps
- [ ] All user inputs validated with schemas
- [ ] File uploads restricted server-side (size, type detected from content, images decoded and re-encoded)
- [ ] No direct use of user input in queries
- [ ] Whitelist validation (not blacklist)
- [ ] Error messages don't leak sensitive info

### 3. SQL Injection Prevention

#### FAIL: NEVER Concatenate SQL
```typescript
// DANGEROUS - SQL Injection vulnerability
const query = `SELECT * FROM users WHERE email = '${userEmail}'`
await db.query(query)
```

#### PASS: ALWAYS Use Parameterized Queries
```typescript
// Safe - parameterized query
const { data } = await supabase
  .from('users')
  .select('*')
  .eq('email', userEmail)

// Or with raw SQL -- the value goes in the params array, never in the
// string. Use your driver's placeholder syntax (Postgres numbers its
// placeholders, MySQL uses "?").
await db.query(
  'SELECT * FROM users WHERE email = ?',
  [userEmail]
)
```

<!-- Do not write a literal dollar-sign-N placeholder anywhere in this file.
     Invoking this skill with arguments substitutes it away, and the example
     above then renders as concatenated SQL -- the exact anti-pattern this
     section warns against. Use "?" and name the Postgres form in prose. -->

#### Verification Steps
- [ ] All database queries use parameterized queries
- [ ] No string concatenation in SQL
- [ ] ORM/query builder used correctly
- [ ] Supabase queries properly sanitized

### 4. Authentication & Authorization

#### JWT Token Handling
```typescript
// FAIL: WRONG: localStorage (vulnerable to XSS)
localStorage.setItem('token', token)

// PASS: CORRECT: httpOnly cookies
res.setHeader('Set-Cookie',
  `token=${token}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=3600`)
```

#### Authorization Checks
```typescript
export async function deleteUser(userId: string, requesterId: string) {
  // ALWAYS verify authorization first
  const requester = await db.users.findUnique({
    where: { id: requesterId }
  })

  if (!requester || requester.role !== 'admin') {
    return NextResponse.json(
      { error: 'Forbidden' },
      { status: 403 }
    )
  }

  // Proceed with deletion
  await db.users.delete({ where: { id: userId } })
}
```

#### Row Level Security (Supabase)
```sql
-- Enable RLS on all tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Users can only view their own data
CREATE POLICY "Users view own data"
  ON users FOR SELECT
  USING (auth.uid() = id);

-- Users can only update their own data
CREATE POLICY "Users update own data"
  ON users FOR UPDATE
  USING (auth.uid() = id);

-- RLS limits rows, not columns. Grant updates only on safe profile columns
-- so users cannot change role/is_admin on their own row. Include PUBLIC and
-- inherited grants in the effective-privileg

> Continued in references/overflow.md (8000-char injection budget).
