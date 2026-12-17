export async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(path)
  if (!response.ok) {
    let message = `a requisição falhou com status ${response.status}`
    try {
      const body = await response.json()
      if (body?.detail?.error) {
        message = body.detail.error
      }
    } catch {
      // Keep the status message.
    }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}
