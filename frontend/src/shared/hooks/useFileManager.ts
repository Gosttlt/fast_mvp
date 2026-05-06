import {useState, useCallback} from 'react'
import {AlertItem, FileItem} from '../types'
import {alertsApi, filesApi} from '../api/files'

export function useFileManager() {
  const [files, setFiles] = useState<FileItem[]>([])
  const [alerts, setAlerts] = useState<AlertItem[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setIsLoading(true)
    setErrorMessage(null)

    try {
      const [filesData, alertsData] = await Promise.all([
        filesApi.getAll(),
        alertsApi.getAll(),
      ])

      setFiles(filesData)
      setAlerts(alertsData)
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Произошла ошибка',
      )
    } finally {
      setIsLoading(false)
    }
  }, [])

  const uploadFile = useCallback(
    async (title: string, file: File) => {
      setIsSubmitting(true)
      setErrorMessage(null)

      try {
        await filesApi.upload(title, file)
        await loadData()
      } catch (error) {
        setErrorMessage(
          error instanceof Error ? error.message : 'Произошла ошибка',
        )
        throw error
      } finally {
        setIsSubmitting(false)
      }
    },
    [loadData],
  )

  return {
    files,
    alerts,
    isLoading,
    isSubmitting,
    errorMessage,
    loadData,
    uploadFile,
  }
}
