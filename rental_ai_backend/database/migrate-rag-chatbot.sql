USE orange_rental;

INSERT INTO permissions (code, name, module_name)
VALUES ('rag:chat', 'Chatbot tư vấn dữ liệu RAG', 'ai')
ON DUPLICATE KEY UPDATE
  name = VALUES(name),
  module_name = VALUES(module_name);

INSERT IGNORE INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.code = 'rag:chat'
WHERE r.code IN ('owner', 'system_staff', 'tenant');

