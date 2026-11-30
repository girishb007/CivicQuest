// Fail before publishing a frontend that cannot reach its backend.
const value = process.env.API_INTERNAL_URL;
let url;
try { url = new URL(value || ''); } catch {
  console.error('Set API_INTERNAL_URL to the deployed HTTPS API origin in Vercel before building.');
  process.exit(1);
}
const host = url.hostname.toLowerCase();
if (url.protocol !== 'https:' || url.username || url.password || url.pathname !== '/' || url.search || url.hash ||
    host === 'localhost' || host.endsWith('.localhost') || host.endsWith('.local') || !host.includes('.') ||
    /^\d{1,3}(\.\d{1,3}){3}$/.test(host) || host.includes(':')) {
  console.error('API_INTERNAL_URL must be a public HTTPS hostname origin, without credentials, a path, or query parameters.');
  process.exit(1);
}
console.log('Vercel API origin configuration passed. Live API readiness must still be verified.');
