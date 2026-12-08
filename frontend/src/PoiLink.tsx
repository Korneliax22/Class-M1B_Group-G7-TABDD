type Props = {
  businessId: string
  name: string | null | undefined
  onOpen: (businessId: string) => void
}

// looks like a link, but only tells the parent which POI to open (no page navigation)
export default function PoiLink({ businessId, name, onOpen }: Props) {
  return (
    <a
      href="#"
      onClick={(e) => {
        e.preventDefault()
        onOpen(businessId)
      }}
    >
      {name ?? businessId}
    </a>
  )
}
