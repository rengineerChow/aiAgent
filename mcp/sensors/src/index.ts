import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import { z } from "zod";
import { config, validateConfig } from './config.js';
import { listEventsAll, listEventTags } from './tools/event-meta.js';
import { getEventProperties } from './tools/property-meta.js';
import { querySegmentationReport } from './tools/segmentation.js';

// 验证配置
validateConfig();

// 初始化 MCP Server
const server = new Server(
  {
    name: "sensors-mcp-server",
    version: "0.1.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

/**
 * 处理列出工具的请求
 * Handle list tools request
 */
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "get_sensors_config",
        description: "获取当前的神策配置信息（仅用于调试）",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
      // 这里可以添加更多的工具
      {
        name: "verify_sensors_config",
        description: "验证神策 OpenAPI 配置是否正确",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
      {
        name: "list_events_all",
        description: "获取神策分析事件列表 (元数据)",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
      {
        name: "list_event_tags",
        description: "获取神策分析事件标签列表 (元数据)",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
      {
        name: "get_event_properties",
        description: "获取指定事件的属性列表",
        inputSchema: {
          type: "object",
          properties: {
            events: {
              type: "array",
              items: {
                type: "string"
              },
              description: "事件名称列表"
            }
          },
          required: ["events"]
        },
      },
      {
        name: "list_event_properties_all",
        description: "获取所有事件的属性列表 (可能比较慢)",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
      {
        name: "query_segmentation_report",
        description: "查询事件分析报告。参数直接对应神策 OpenAPI 的 SegmentationReportRequest 结构。",
        inputSchema: {
          type: "object",
          properties: {
            measures: {
              type: "array",
              description: "要查询的指标集合，例如 [{\"event_name\":\"$MPShow\",\"aggregator\":\"general\"}]",
              items: {
                type: "object",
                properties: {
                  event_name: { type: "string", description: "事件名称，例如 $AppClick、web_workgroup_nav_menu_cli" },
                  aggregator: { type: "string", description: "聚合方式，例如 general（总次数）、unique（去重数/人数）" },
                  field: { type: "string", description: "聚合字段（可选），例如 event.$AppClick.$event_duration" },
                  name: { type: "string", description: "自定义指标名称（可选）" },
                  filter: {
                    type: "object",
                    description: "针对当前指标的筛选条件（可选）"
                  }
                },
                required: ["event_name", "aggregator"]
              }
            },
            from_date: {
              type: "string",
              description: "查询日期范围的开始时间，格式为 yyyy-MM-dd，例如 2026-01-01"
            },
            to_date: {
              type: "string",
              description: "查询日期范围的结束时间，格式为 yyyy-MM-dd，例如 2026-01-31"
            },
            unit: {
              type: "string",
              description: "查看的时间粒度：HOUR（按小时）、DAY（按天）、WEEK（按周）、MONTH（按月）、YEAR（按年）",
              enum: ["HOUR", "DAY", "WEEK", "MONTH", "YEAR"]
            },
            by_fields: {
              type: "array",
              description: "按什么维度查看，例如 [\"event.$Anything.$country\", \"user.province\"]",
              items: { type: "string" }
            },
            filter: {
              type: "object",
              description: "全局过滤条件，格式为 {\"relation\":\"AND\",\"conditions\":[{\"field\":\"event.$Anything.$country\",\"function\":\"equal\",\"params\":[\"中国\"]}]}"
            },
            rollup: {
              type: "boolean",
              description: "查询汇总或者明细数据，true 为汇总，false 为明细"
            },
            sampling_factor: {
              type: "integer",
              description: "抽样因子，64 为全量，32 为 1/2 抽样"
            },
            limit: {
              type: "integer",
              description: "返回的最大行数，-1 表示返回尽量多的数据"
            },
            use_cache: {
              type: "boolean",
              description: "是否使用缓存"
            }
          },
          required: ["measures", "from_date", "to_date", "unit"]
        },
      },
    ],
  };
});

/**
 * 处理调用工具的请求
 * Handle call tool request
 */
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    if (name === "get_sensors_config") {
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({
              url: config.saUrl,
              project: config.saProject,
              hasApiKey: !!config.saApiKey,
              hasApiSecret: !!config.saApiSecret
            }, null, 2),
          },
        ],
      };
    }

    if (name === "verify_sensors_config") {
      if (!config.saUrl || !config.saProject || !config.saApiKey) {
        throw new Error("缺少必要的配置信息 (SA_URL, SA_PROJECT, SA_API_KEY)");
      }

      // 移除 URL 末尾的斜杠
      const baseUrl = config.saUrl.replace(/\/$/, '');
      // const apiUrl = `${baseUrl}/api/v3/analytics/v1/project/list`;
      const apiUrl = `${baseUrl}/api/v3/analytics/v1/dashboard/navigation`;

      console.error(`正在验证配置，请求 URL: ${apiUrl}`);

      // 尝试多种认证方式组合
      // Try multiple authentication combinations
      const authMethods: {
        type: string;
        url: string;
        headers: Record<string, string>;
      }[] = [
        // Method 1: Header Authentication (Standard)
        {
          type: 'Header',
          url: apiUrl,
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'sensorsdata-project': config.saProject,
            'api-key': config.saApiKey
          }
        }
      ];

      const results = [];
      
      for (const method of authMethods) {
        console.error(`尝试认证方式: ${method.type}, URL: ${method.url}`);
        try {
          const response = await fetch(method.url, {
            method: 'GET',
            headers: method.headers
          });

          const status = response.status;
          const responseText = await response.text();
          
          let responseData;
          try {
            responseData = JSON.parse(responseText);
          } catch (e) {
            responseData = responseText;
          }

          results.push({
            method: method.type,
            status,
            success: response.ok,
            data: responseData
          });

          if (response.ok) {
            return {
              content: [
                {
                  type: "text",
                  text: `验证成功 (使用 ${method.type} 方式)！\n状态码: ${status}\n响应数据: ${JSON.stringify(responseData, null, 2)}`,
                },
              ],
            };
          }
        } catch (error) {
           results.push({
            method: method.type,
            error: error instanceof Error ? error.message : String(error)
          });
        }
      }

      // If all failed
      return {
        content: [
          {
            type: "text",
            text: `所有验证方式均失败。\n详细结果:\n${JSON.stringify(results, null, 2)}`,
          },
        ],
        isError: true,
      };
    }

    if (name === "list_events_all") {
      const data = await listEventsAll();
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(data, null, 2),
          },
        ],
      };
    }

    if (name === "list_event_tags") {
      const data = await listEventTags();
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(data, null, 2),
          },
        ],
      };
    }

    if (name === "get_event_properties") {
      // 验证参数
      const { events } = args as { events: string[] };
      if (!events || !Array.isArray(events) || events.length === 0) {
        throw new Error("必须提供 events 参数，且为非空字符串数组");
      }

      const data = await getEventProperties(events);
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(data, null, 2),
          },
        ],
      };
    }

    if (name === "list_event_properties_all") {
       const data = await getEventProperties([]);
       return {
         content: [
           {
             type: "text",
             text: JSON.stringify(data, null, 2),
           },
         ],
       };
    }

    if (name === "query_segmentation_report") {
       const data = await querySegmentationReport(args);
       return {
         content: [
           {
             type: "text",
             text: JSON.stringify(data, null, 2),
           },
         ],
       };
    }

    throw new Error(`未知工具: ${name}`);
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : String(error);
    return {
      content: [
        {
          type: "text",
          text: `执行出错: ${errorMessage}`,
        },
      ],
      isError: true,
    };
  }
});

/**
 * 启动服务器
 * Start the server
 */
async function main() {
  // 使用 stdio 传输协议
  const transport = new StdioServerTransport();
  await server.connect(transport);
  
  // 日志输出到 stderr，因为 stdout 用于通信
  console.error("Sensors MCP Server 已启动，使用 stdio 协议");
}

main().catch((error) => {
  console.error("服务器启动失败:", error);
  process.exit(1);
});
