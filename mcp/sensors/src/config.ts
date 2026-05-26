/*
 * Copyright © 2020-2026 Ocean Galaxy Inc. All Rights Reserved.
 * @Description: 
 * @LastEditors: yongqiang
 * @LastEditTime: 2026-02-23 17:31:50
 */
import dotenv from 'dotenv';
import path from 'path';

// 加载 .env 文件
// Load .env file
dotenv.config({ path: path.resolve(__dirname, '../.env') });

/**
 * 环境变量配置
 * Configuration from environment variables
 */
export const config = {
  // 神策数据接收地址
  // Sensors Analytics URL
  saUrl: process.env.SA_URL || '',
  
  // 神策项目名称
  // Sensors Analytics Project
  saProject: process.env.SA_PROJECT || '',
  
  // 神策 API Key
  // Sensors Analytics API Key
  saApiKey: process.env.SA_API_KEY || '',
  
  // 神策 API Secret
  // Sensors Analytics API Secret
  saApiSecret: process.env.SA_API_SECRET || '',
};

// 检查必要的环境变量配置
// Validate required configuration
export function validateConfig() {
  const missing = [];
  if (!config.saUrl) missing.push('SA_URL');
  if (!config.saProject) missing.push('SA_PROJECT');
  // API Key 和 Secret 根据实际需求可能是可选的，这里暂且标记为需要注意
  // API Key and Secret might be optional depending on usage, noting them here
  
  if (missing.length > 0) {
    console.warn(`警告: 缺少环境变量配置: ${missing.join(', ')}`);
  }
}
