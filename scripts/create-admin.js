// Usage: npm run create-admin -- you@example.com "a long password" [Your Name]
import { createUser } from '../db.js';
const [email, password, ...name] = process.argv.slice(2);
if (!email || !password) { console.log('Usage: npm run create-admin -- you@example.com "a long password" [Your Name]'); process.exit(1); }
try { createUser({ email, password, name: name.join(' '), role: 'admin' }); console.log('Admin account created for ' + email); }
catch (e) { console.error(/UNIQUE/.test(e.message) ? 'That email already has an account.' : e.message); process.exit(1); }
