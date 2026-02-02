#!/usr/bin/env python3
"""简单的MCP测试脚本"""
import asyncio
import json
import sys
import os

async def test_mcp():
    """测试MCP服务器"""
    # 设置环境变量
    env = os.environ.copy()
    env['GEMINI_API_KEY'] = 'test_key'
    env['REPO_PATH'] = '/app/auto-mcp-upload/data/2652'
    
    # 启动服务器
    process = await asyncio.create_subprocess_exec(
        sys.executable, '-m', 'yellhorn_mcp.cli',
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env,
        cwd='/app/auto-mcp-upload/data/2652'
    )
    
    # 等待服务器启动
    await asyncio.sleep(2)
    
    # 发送初始化请求
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {}
            },
            "clientInfo": {
                "name": "test-client",
                "version": "1.0.0"
            }
        }
    }
    
    request_json = json.dumps(init_request) + '\n'
    process.stdin.write(request_json.encode())
    await process.stdin.drain()
    
    # 读取响应
    try:
        response_line = await asyncio.wait_for(process.stdout.readline(), timeout=10)
        if response_line:
            response = json.loads(response_line.decode())
            print(f"初始化响应: {json.dumps(response, indent=2)}")
            
            # 发送initialized通知
            initialized_notification = {
                "jsonrpc": "2.0",
                "method": "notifications/initialized"
            }
            
            initialized_json = json.dumps(initialized_notification) + '\n'
            process.stdin.write(initialized_json.encode())
            await process.stdin.drain()
            
            # 发送工具列表请求
            tools_request = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/list"
            }
            
            tools_json = json.dumps(tools_request) + '\n'
            process.stdin.write(tools_json.encode())
            await process.stdin.drain()
            
            # 读取工具列表响应
            tools_response_line = await asyncio.wait_for(process.stdout.readline(), timeout=10)
            if tools_response_line:
                tools_response = json.loads(tools_response_line.decode())
                print(f"\n工具列表响应: {json.dumps(tools_response, indent=2, ensure_ascii=False)}")
                
                if 'result' in tools_response and 'tools' in tools_response['result']:
                    tools = tools_response['result']['tools']
                    print(f"\n成功获取到 {len(tools)} 个工具:")
                    for tool in tools:
                        print(f"  - {tool.get('name', 'unknown')}: {tool.get('description', 'no description')[:100]}")
                else:
                    print(f"\n工具列表格式错误: {tools_response}")
            else:
                print("未收到工具列表响应")
        else:
            print("未收到初始化响应")
    except asyncio.TimeoutError:
        print("请求超时")
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}")
    finally:
        # 清理
        process.terminate()
        await asyncio.wait_for(process.wait(), timeout=5)

if __name__ == "__main__":
    asyncio.run(test_mcp())
