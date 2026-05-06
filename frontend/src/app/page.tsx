import Link from 'next/link'

export default function Page() {
  return (
    <Link
      style={{textAlign: 'center', width: '100%', display: 'block'}}
      href='/file_sharing'
    >
      Файлообменник
    </Link>
  )
}
