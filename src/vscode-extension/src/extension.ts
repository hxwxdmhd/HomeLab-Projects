import * as vscode from 'vscode';
import axios from 'axios';
import { v4 as uuidv4 } from 'uuid';

interface ContextData {
    session_id: string;
    content: {
        code?: string;
        language?: string;
        file_path?: string;
        selection?: string;
        workspace?: string;
    };
    metadata?: {
        user?: string;
        timestamp?: string;
        editor_info?: any;
    };
}

interface ContextResponse {
    session_id: string;
    content: any;
    metadata?: any;
    timestamp: string;
    success: boolean;
}

export function activate(context: vscode.ExtensionContext) {
    console.log('NoxPanel AI Integration extension is now active!');

    // Register commands
    const pushContextCommand = vscode.commands.registerCommand('noxpanel.pushContext', async () => {
        await pushContext();
    });

    const pullContextCommand = vscode.commands.registerCommand('noxpanel.pullContext', async () => {
        await pullContext();
    });

    const showDashboardCommand = vscode.commands.registerCommand('noxpanel.showDashboard', async () => {
        await showDashboard();
    });

    // Register event listeners
    const onDidSaveDocument = vscode.workspace.onDidSaveTextDocument(async (document) => {
        const config = vscode.workspace.getConfiguration('noxpanel');
        const autoSync = config.get<boolean>('autoSync');
        
        if (autoSync) {
            await pushContext();
        }
    });

    context.subscriptions.push(
        pushContextCommand,
        pullContextCommand,
        showDashboardCommand,
        onDidSaveDocument
    );

    // Show welcome message
    vscode.window.showInformationMessage('NoxPanel AI Integration is ready!');
}

async function pushContext(): Promise<void> {
    try {
        const config = vscode.workspace.getConfiguration('noxpanel');
        const apiUrl = config.get<string>('apiUrl') || 'http://localhost:8000';
        const apiKey = config.get<string>('apiKey');
        let sessionId = config.get<string>('sessionId');

        if (!apiKey) {
            vscode.window.showErrorMessage('Please set your NoxPanel API key in settings');
            return;
        }

        // Generate session ID if not set
        if (!sessionId) {
            sessionId = uuidv4();
            await config.update('sessionId', sessionId, vscode.ConfigurationTarget.Global);
        }

        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor found');
            return;
        }

        const document = editor.document;
        const selection = editor.selection;
        const selectedText = selection.isEmpty ? document.getText() : document.getText(selection);

        const contextData: ContextData = {
            session_id: sessionId,
            content: {
                code: selectedText,
                language: document.languageId,
                file_path: document.uri.fsPath,
                selection: selection.isEmpty ? 'full_file' : `${selection.start.line}:${selection.start.character}-${selection.end.line}:${selection.end.character}`,
                workspace: vscode.workspace.name || 'unknown'
            },
            metadata: {
                user: process.env.USER || process.env.USERNAME || 'unknown',
                timestamp: new Date().toISOString(),
                editor_info: {
                    version: vscode.version,
                    language: document.languageId,
                    line_count: document.lineCount,
                    file_size: document.getText().length
                }
            }
        };

        const response = await axios.post(
            `${apiUrl}/context/push`,
            contextData,
            {
                headers: {
                    'X-API-Key': apiKey,
                    'Content-Type': 'application/json'
                }
            }
        );

        if (response.data.success) {
            vscode.window.showInformationMessage(
                `Context pushed successfully! Session: ${sessionId.substring(0, 8)}...`
            );
        } else {
            vscode.window.showErrorMessage('Failed to push context');
        }

    } catch (error) {
        console.error('Error pushing context:', error);
        vscode.window.showErrorMessage(`Error pushing context: ${error}`);
    }
}

async function pullContext(): Promise<void> {
    try {
        const config = vscode.workspace.getConfiguration('noxpanel');
        const apiUrl = config.get<string>('apiUrl') || 'http://localhost:8000';
        const apiKey = config.get<string>('apiKey');
        const sessionId = config.get<string>('sessionId');

        if (!apiKey) {
            vscode.window.showErrorMessage('Please set your NoxPanel API key in settings');
            return;
        }

        if (!sessionId) {
            vscode.window.showErrorMessage('No session ID found. Please push context first.');
            return;
        }

        const response = await axios.get(
            `${apiUrl}/context/pull/${sessionId}`,
            {
                headers: {
                    'X-API-Key': apiKey
                }
            }
        );

        const contextData: ContextResponse = response.data;

        if (contextData.success) {
            // Show context in a new document
            const doc = await vscode.workspace.openTextDocument({
                content: JSON.stringify(contextData, null, 2),
                language: 'json'
            });

            await vscode.window.showTextDocument(doc);
            
            vscode.window.showInformationMessage(
                `Context pulled successfully! Session: ${sessionId.substring(0, 8)}...`
            );
        } else {
            vscode.window.showErrorMessage('Failed to pull context');
        }

    } catch (error) {
        console.error('Error pulling context:', error);
        if (axios.isAxiosError(error) && error.response?.status === 404) {
            vscode.window.showErrorMessage('Session not found. Please push context first.');
        } else {
            vscode.window.showErrorMessage(`Error pulling context: ${error}`);
        }
    }
}

async function showDashboard(): Promise<void> {
    try {
        const config = vscode.workspace.getConfiguration('noxpanel');
        const apiUrl = config.get<string>('apiUrl') || 'http://localhost:8000';
        const apiKey = config.get<string>('apiKey');

        if (!apiKey) {
            vscode.window.showErrorMessage('Please set your NoxPanel API key in settings');
            return;
        }

        const response = await axios.get(
            `${apiUrl}/context/sessions`,
            {
                headers: {
                    'X-API-Key': apiKey
                }
            }
        );

        const sessions = response.data.sessions;
        const sessionCount = response.data.count;

        // Create dashboard panel
        const panel = vscode.window.createWebviewPanel(
            'noxpanelDashboard',
            'NoxPanel Dashboard',
            vscode.ViewColumn.Two,
            {
                enableScripts: true
            }
        );

        panel.webview.html = getDashboardHtml(sessions, sessionCount, apiUrl);

        vscode.window.showInformationMessage(`Dashboard opened with ${sessionCount} sessions`);

    } catch (error) {
        console.error('Error showing dashboard:', error);
        vscode.window.showErrorMessage(`Error showing dashboard: ${error}`);
    }
}

function getDashboardHtml(sessions: any[], sessionCount: number, apiUrl: string): string {
    const sessionsList = sessions.map(session => `
        <div class="session-item">
            <h3>Session: ${session.session_id.substring(0, 8)}...</h3>
            <p><strong>Created:</strong> ${new Date(session.timestamp).toLocaleString()}</p>
            <p><strong>Last Accessed:</strong> ${new Date(session.last_accessed).toLocaleString()}</p>
            <p><strong>Has Metadata:</strong> ${session.has_metadata ? 'Yes' : 'No'}</p>
        </div>
    `).join('');

    return `
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>NoxPanel Dashboard</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: var(--vscode-editor-background);
                color: var(--vscode-editor-foreground);
            }
            .header {
                border-bottom: 1px solid var(--vscode-panel-border);
                padding-bottom: 10px;
                margin-bottom: 20px;
            }
            .session-item {
                border: 1px solid var(--vscode-panel-border);
                padding: 15px;
                margin-bottom: 10px;
                border-radius: 5px;
                background-color: var(--vscode-panel-background);
            }
            .session-item h3 {
                margin: 0 0 10px 0;
                color: var(--vscode-textLink-foreground);
            }
            .session-item p {
                margin: 5px 0;
            }
            .stats {
                background-color: var(--vscode-inputOption-activeBackground);
                padding: 10px;
                border-radius: 5px;
                margin-bottom: 20px;
            }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>NoxPanel AI Integration Dashboard</h1>
            <p>API URL: ${apiUrl}</p>
        </div>
        
        <div class="stats">
            <h2>Statistics</h2>
            <p><strong>Active Sessions:</strong> ${sessionCount}</p>
            <p><strong>Last Updated:</strong> ${new Date().toLocaleString()}</p>
        </div>
        
        <div class="sessions">
            <h2>Active Sessions</h2>
            ${sessionsList || '<p>No active sessions found.</p>'}
        </div>
    </body>
    </html>
    `;
}

export function deactivate() {
    console.log('NoxPanel AI Integration extension is now deactivated.');
}