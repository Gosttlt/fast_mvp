import {FileItem, AlertItem} from '../types'

const API_BASE_URL = 'http://localhost:8000'

export const filesApi = {
  async getAll(): Promise<FileItem[]> {
    const response = await fetch(`${API_BASE_URL}/files`, {cache: 'no-store'})
    if (!response.ok) {
      throw new Error('Не удалось загрузить файлы')
    }
    return response.json()
  },

  async upload(title: string, file: File): Promise<FileItem> {
    const formData = new FormData()
    formData.append('title', title)
    formData.append('file', file)

    const response = await fetch(`${API_BASE_URL}/files`, {
      method: 'POST',
      body: formData,
    })

    if (!response.ok) {
      throw new Error('Не удалось загрузить файл')
    }

    return response.json()
  },

  getDownloadUrl(fileId: string): string {
    return `${API_BASE_URL}/files/${fileId}/download`
  },
}

export const alertsApi = {
  async getAll(): Promise<AlertItem[]> {
    const response = await fetch(`${API_BASE_URL}/alerts`, {cache: 'no-store'})
    if (!response.ok) {
      throw new Error('Не удалось загрузить алерты')
    }
    return response.json()
  },
}
