import type { Metadata } from 'next'
import { Suspense } from 'react'
import { getProduct, getStock } from '@/lib/products'

type Props = { params: Promise<{ slug: string }> }

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params
  const product = await getProduct(slug)
  return {
    title: `${product.name} | Fernpack`,
    description: product.summary,
    alternates: { canonical: `/products/${slug}` },
    openGraph: { images: [product.image] },
  }
}

export default async function ProductPage({ params }: Props) {
  const { slug } = await params
  const product = await getProduct(slug)
  return (
    <main>
      <h1>{product.name}</h1>
      <p>{product.summary}</p>
      <p>£{product.price}</p>
      <Suspense fallback={<p>Checking stock…</p>}>
        <Stock slug={slug} />
      </Suspense>
    </main>
  )
}

async function Stock({ slug }: { slug: string }) {
  const count = await getStock(slug)
  return <p>{count > 0 ? `${count} in stock` : 'Out of stock'}</p>
}
