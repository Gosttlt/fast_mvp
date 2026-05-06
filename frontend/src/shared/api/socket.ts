export const connectWS = onMessage => {
  const socket = new WebSocket('ws://localhost:8000/ws')
  socket.onmessage = event => {
    if (event.data === 'refresh') onMessage()
  }
  socket.onclose = () => setTimeout(() => connectWS(onMessage), 3000)
  return socket
}
