"use client";

import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Checkbox, Input, Label, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow, Textarea } from "@/components/ui";
import { api, type BatchOperationResponse, type KnowledgeDocument, type KnowledgeSearchResult } from "@/lib/api";
import { extractErrorMessage } from "@/lib/utils";

function buildBatchSummary(action: string, result: BatchOperationResponse) {
  const failedItems = result.items.filter((item) => !item.success).slice(0, 2);
  const suffix =
    failedItems.length > 0
      ? ` 失败示例：${failedItems.map((item) => `${item.item_id}（${item.message || "执行失败"}）`).join("；")}`
      : "";
  return `${action}完成：成功 ${result.success_count} 条，失败 ${result.failure_count} 条。${suffix}`.trim();
}

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [results, setResults] = useState<KnowledgeSearchResult[]>([]);
  const [query, setQuery] = useState("");
  const [source, setSource] = useState("upload");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [selectedDocumentIds, setSelectedDocumentIds] = useState<string[]>([]);
  const [batchDeleting, setBatchDeleting] = useState(false);

  async function loadDocuments() {
    setLoading(true);
    setError(null);
    try {
      const response = await api.getKnowledgeDocuments();
      setDocuments(response.data.items);
    } catch (loadError) {
      setError(extractErrorMessage(loadError));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadDocuments();
  }, []);

  useEffect(() => {
    setSelectedDocumentIds((prev) => prev.filter((id) => documents.some((document) => document.document_id === id)));
  }, [documents]);

  const allDocumentsChecked = useMemo(
    () => documents.length > 0 && documents.every((document) => selectedDocumentIds.includes(document.document_id)),
    [documents, selectedDocumentIds]
  );

  async function handleUpload() {
    if (!selectedFile) return;
    setUploading(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.uploadKnowledge(selectedFile, source);
      setSuccess(`上传成功：${response.data.file_name}，共生成 ${response.data.chunk_count} 个切片`);
      setSelectedFile(null);
      await loadDocuments();
    } catch (uploadError) {
      setError(extractErrorMessage(uploadError));
    } finally {
      setUploading(false);
    }
  }

  async function handleSearch() {
    if (!query.trim()) return;
    setSearching(true);
    setError(null);
    try {
      const response = await api.searchKnowledge({ query, top_k: 5 });
      setResults(response.data.items);
    } catch (searchError) {
      setError(extractErrorMessage(searchError));
    } finally {
      setSearching(false);
    }
  }

  async function handleDelete(documentId: string) {
    setError(null);
    setSuccess(null);
    try {
      await api.deleteKnowledgeDocument(documentId);
      setSuccess("文档已删除");
      await loadDocuments();
    } catch (deleteError) {
      setError(extractErrorMessage(deleteError));
    }
  }

  function toggleDocumentSelection(documentId: string, checked: boolean) {
    setSelectedDocumentIds((prev) => {
      if (checked) {
        return prev.includes(documentId) ? prev : [...prev, documentId];
      }
      return prev.filter((id) => id !== documentId);
    });
  }

  async function handleBatchDelete() {
    if (selectedDocumentIds.length === 0) return;
    setBatchDeleting(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchDeleteKnowledgeDocuments({ document_ids: selectedDocumentIds });
      setSuccess(buildBatchSummary("批量删除文档", response.data));
      setSelectedDocumentIds([]);
      await loadDocuments();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchDeleting(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="知识库"
        description="支持文档上传、文档列表管理和基于关键词与语义的知识检索。"
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {success ? <Alert tone="success">{success}</Alert> : null}

      <div className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">上传文档</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>来源标记</Label>
              <Input value={source} onChange={(event) => setSource(event.target.value)} placeholder="例如 upload / sales-manual" />
            </div>
            <div className="space-y-2">
              <Label>选择文件</Label>
              <Input type="file" onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)} />
              <div className="text-xs text-slate-500">支持后端解析器当前已接入的 PDF、TXT、DOCX、DOC 等格式。</div>
            </div>
            <Button onClick={() => void handleUpload()} disabled={!selectedFile || uploading}>
              {uploading ? "上传中..." : "上传并入库"}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">搜索知识库</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Textarea value={query} onChange={(event) => setQuery(event.target.value)} placeholder="输入问题或关键词，例如：销售自动化如何缩短商机跟进周期？" />
            <div className="flex justify-end">
              <Button onClick={() => void handleSearch()} disabled={!query.trim() || searching}>
                {searching ? "检索中..." : "开始检索"}
              </Button>
            </div>
            <div className="space-y-3">
              {results.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">输入问题后可查看检索结果与得分。</div>
              ) : (
                results.map((item) => (
                  <div key={item.id} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone="info">综合分 {item.score.toFixed(3)}</Badge>
                      <Badge>语义 {item.semantic_score.toFixed(3)}</Badge>
                      <Badge>关键词 {item.keyword_score.toFixed(3)}</Badge>
                    </div>
                    <p className="mt-3 text-sm leading-6 text-slate-700">{item.text}</p>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">文档列表</CardTitle>
        </CardHeader>
        <CardContent>
          {!loading && documents.length > 0 ? (
            <div className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl border border-sky-100 bg-sky-50 px-4 py-3 text-sm">
              <span className="font-medium text-sky-900">已选 {selectedDocumentIds.length} 个文档</span>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setSelectedDocumentIds(allDocumentsChecked ? [] : documents.map((document) => document.document_id))}
              >
                {allDocumentsChecked ? "取消全选" : "全选文档"}
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setSelectedDocumentIds([])} disabled={selectedDocumentIds.length === 0}>
                清空选择
              </Button>
              <Button size="sm" variant="destructive" onClick={() => void handleBatchDelete()} disabled={selectedDocumentIds.length === 0 || batchDeleting}>
                {batchDeleting ? "删除中..." : "批量删除"}
              </Button>
            </div>
          ) : null}
          {loading ? (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {Array.from({ length: 3 }).map((_, index) => (
                <div key={index} className="rounded-2xl border border-slate-100 p-5">
                  <div className="h-5 w-24 animate-pulse rounded bg-slate-200/70" />
                  <div className="mt-3 h-4 w-full animate-pulse rounded bg-slate-200/70" />
                </div>
              ))}
            </div>
          ) : documents.length === 0 ? (
            <EmptyState title="知识库为空" description="上传文档后即可在此处查看文档列表，并支持删除。" />
          ) : (
            <Table>
              <TableInner>
                <TableHead>
                  <tr>
                    <TableHeaderCell className="w-12">
                      <Checkbox
                        checked={allDocumentsChecked}
                        onChange={(event) => setSelectedDocumentIds(event.target.checked ? documents.map((document) => document.document_id) : [])}
                        aria-label="全选知识库文档"
                      />
                    </TableHeaderCell>
                    <TableHeaderCell>文档</TableHeaderCell>
                    <TableHeaderCell>类型 / 切片数</TableHeaderCell>
                    <TableHeaderCell>文档 ID</TableHeaderCell>
                    <TableHeaderCell className="text-right">操作</TableHeaderCell>
                  </tr>
                </TableHead>
                <TableBody>
                  {documents.map((document) => (
                    <TableRow key={document.document_id}>
                      <TableCell>
                        <Checkbox
                          checked={selectedDocumentIds.includes(document.document_id)}
                          onChange={(event) => toggleDocumentSelection(document.document_id, event.target.checked)}
                          aria-label={`选择文档 ${document.file_name}`}
                        />
                      </TableCell>
                      <TableCell className="font-medium text-slate-900">{document.file_name}</TableCell>
                      <TableCell>
                        <div>{document.file_type}</div>
                        <div className="mt-1 text-xs text-slate-500">{document.chunk_count} 个切片</div>
                      </TableCell>
                      <TableCell className="max-w-xs truncate">{document.document_id}</TableCell>
                      <TableCell>
                        <div className="flex justify-end">
                          <Button variant="destructive" onClick={() => void handleDelete(document.document_id)}>
                            删除
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </TableInner>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
