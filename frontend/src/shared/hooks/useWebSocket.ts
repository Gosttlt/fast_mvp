import {useEffect, useRef, useCallback} from 'react'
import {connectWS} from '../api/socket'

export function useWebSocket(onRefresh: () => void) {
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    wsRef.current = connectWS(() => {
      onRefresh()
    })

    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [onRefresh])

  return wsRef.current
}
