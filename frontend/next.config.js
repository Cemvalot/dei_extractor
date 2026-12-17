/** @type {import('next').NextConfig} */
const nextConfig = {
  ...(process.env.DESKTOP_EXPORT === '1' ? { output: 'export', trailingSlash: true } : {}),
  env: {
    NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL || '/api',
  },
}

module.exports = nextConfig
