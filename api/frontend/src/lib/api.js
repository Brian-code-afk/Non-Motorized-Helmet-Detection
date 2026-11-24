/** 后端契约的访问层：全站只有这里发请求，视图不直接 fetch。 */
async function request(url, options = {}) {
  const response = await fetch(url, options)
  let data = null
  try {
    data = await response.json()
  } catch (error) {
    throw new Error(`响应不是合法 JSON（${response.status}）`)
  }
  if (!response.ok) {
    throw new Error(data?.error || response.statusText || '请求失败')
  }
  return data
}

export function getModelInfo() {
  return request('/api/model/info')
}

export function getModelClasses() {
  return request('/api/model/classes')
}

export function getDetectHistory() {
  return request('/api/detect/history')
}

export function detectImage(file, conf, imgsz) {
  const form = new FormData()
  form.append('file', file)
  const query = `conf=${encodeURIComponent(conf)}&imgsz=${encodeURIComponent(imgsz)}`
  return request(`/api/detect?${query}`, { method: 'POST', body: form })
}

export function annotatedUrl(base64) {
  return base64 ? `data:image/jpeg;base64,${base64}` : ''
}
