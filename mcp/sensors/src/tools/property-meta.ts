import { config } from '../config.js';

const BASE_URL = '/api/v3/analytics/v1';

/**
 * 通用的请求头生成函数
 */
function getHeaders() {
  return {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    'sensorsdata-project': config.saProject,
    'api-key': config.saApiKey
  };
}

/**
 * 获取完整的 API URL
 */
function getFullUrl(path: string): string {
  const baseUrl = config.saUrl.replace(/\/$/, '');
  return `${baseUrl}${BASE_URL}${path}`;
}

/**
 * 验证配置是否就绪
 */
function checkConfig() {
  if (!config.saUrl || !config.saProject || !config.saApiKey) {
    throw new Error("缺少必要的配置信息 (SA_URL, SA_PROJECT, SA_API_KEY)");
  }
}

/**
 * 获取指定事件的属性信息
 * Path: /property-meta/event-properties
 * Method: POST
 * 
 * @param eventNames 事件名称列表
 */
export async function getEventProperties(eventNames: string[]) {
  checkConfig();
  const url = getFullUrl('/property-meta/event-properties');
  console.error(`Fetching event properties from: ${url} for events: ${eventNames.join(', ')}`);

  const response = await fetch(url, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({
      events: eventNames
    }),
    signal: AbortSignal.timeout(10000) // 10s timeout
  });

  const responseText = await response.text();
  let responseData;
  try {
    responseData = JSON.parse(responseText);
  } catch (e) {
    responseData = responseText;
  }

  if (!response.ok) {
    throw new Error(`API request failed with status ${response.status}: ${JSON.stringify(responseData)}`);
  }

  return responseData;
}
