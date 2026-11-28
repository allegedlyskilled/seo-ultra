import type { Metadata } from 'next'

export const metadata: Metadata = {
  metadataBase: new URL('https://www.fernpack.example'),
  title: 'Fernpack',
  description: 'Lightweight walking and running kit, made in Kendal.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-GB">
      <body>{children}</body>
    </html>
  )
}
