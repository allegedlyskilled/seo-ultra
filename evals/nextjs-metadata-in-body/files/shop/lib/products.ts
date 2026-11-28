const API = process.env.CATALOG_API ?? 'https://catalog.internal.example'

export type Product = { slug: string; name: string; summary: string; price: number; image: string }

// Catalogue entries change a few times a year. Stock changes by the minute.
export async function getProduct(slug: string): Promise<Product> {
  const res = await fetch(`${API}/products/${slug}`, { cache: 'no-store' })
  return res.json()
}

export async function getStock(slug: string): Promise<number> {
  const res = await fetch(`${API}/stock/${slug}`, { cache: 'no-store' })
  return (await res.json()).count
}
