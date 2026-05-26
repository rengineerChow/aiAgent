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
 * 获取事件列表
 * Path: /event-meta/events/all
 */
export async function listEventsAll() {
  checkConfig();
  const url = getFullUrl('/event-meta/events/all');
  console.error(`Fetching events from: ${url}`);

  const response = await fetch(url, {
    method: 'GET',
    headers: getHeaders()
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

/**
 * 获取事件标签列表
 * Path: /event-meta/events/tags
 */
export async function listEventTags() {
  checkConfig();
  const url = getFullUrl('/event-meta/events/tags');
  console.error(`Fetching event tags from: ${url}`);

  const response = await fetch(url, {
    method: 'GET',
    headers: getHeaders()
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
