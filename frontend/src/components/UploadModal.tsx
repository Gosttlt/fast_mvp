import {FormEvent, useState} from 'react'
import {Modal, Form, Button} from 'react-bootstrap'

interface UploadModalProps {
  show: boolean
  onHide: () => void
  onSubmit: (title: string, file: File) => Promise<void>
  isSubmitting: boolean
}

export function UploadModal({
  show,
  onHide,
  onSubmit,
  isSubmitting,
}: UploadModalProps) {
  const [title, setTitle] = useState('')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!title.trim() || !selectedFile) return
    await onSubmit(title, selectedFile)
    setTitle('')
    setSelectedFile(null)
  }

  return (
    <Modal show={show} onHide={onHide} centered>
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton>
          <Modal.Title>Добавить файл</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form.Group className='mb-3'>
            <Form.Label>Название</Form.Label>
            <Form.Control
              value={title}
              onChange={event => setTitle(event.target.value)}
              placeholder='Например, Договор с подрядчиком'
            />
          </Form.Group>
          <Form.Group>
            <Form.Label>Файл</Form.Label>
            <Form.Control
              type='file'
              onChange={event =>
                setSelectedFile(
                  (event.target as HTMLInputElement).files?.[0] ?? null,
                )
              }
            />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant='outline-secondary' onClick={onHide}>
            Отмена
          </Button>
          <Button type='submit' variant='primary' disabled={isSubmitting}>
            {isSubmitting ? 'Загрузка...' : 'Сохранить'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  )
}
