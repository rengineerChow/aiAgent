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
 * 查询事件分析报告
 * Path: /model/segmentation/report
 * Method: POST
 * 
 * MCP 工具的 inputSchema 已与神策 OpenAPI 的 SegmentationReportRequest 结构对齐，
 * 参数（measures, from_date, to_date, unit, by_fields, filter 等）直接透传给神策 API，
 * 无需额外的字段映射或转换。
 * 
 * @param requestBody 查询参数，直接对应神策 API 请求体
 */
export async function querySegmentationReport(requestBody: any) {
  checkConfig();
  const url = getFullUrl('/model/segmentation/report');

  console.error(`Querying segmentation report from: ${url}`);
  console.error(`Request body: ${JSON.stringify(requestBody, null, 2)}`);

  const response = await fetch(url, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify(requestBody),
    signal: AbortSignal.timeout(30000) // 30s timeout for report query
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
