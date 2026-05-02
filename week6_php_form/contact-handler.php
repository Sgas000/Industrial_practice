<?php
declare(strict_types=1);


header('Content-Type: application/json; charset=utf-8');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    exit(json_encode(['success' => false, 'errors' => ['_' => 'Method not allowed.']]));
}

$rawBody = file_get_contents('php://input');
$data    = json_decode($rawBody, associative: true);

if (json_last_error() !== JSON_ERROR_NONE || !is_array($data)) {
    http_response_code(400);
    exit(json_encode(['success' => false, 'errors' => ['_' => 'Invalid JSON body.']]));
}

$get = fn(string $key): string => trim($data[$key] ?? '');


if (!empty($data['_hp'])) {
    // Bot detected – pretend success so the bot doesn't retry
    exit(json_encode(['success' => true]));
}


$errors = [];

$name = $get('name');
if (strlen($name) < 2) {
    $errors['name'] = 'Name must be at least 2 characters.';
} elseif (strlen($name) > 100) {
    $errors['name'] = 'Name is too long (max 100 characters).';
}

$email = $get('email');
if ($email === '') {
    $errors['email'] = 'Email is required.';
} elseif (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    $errors['email'] = 'Please enter a valid email address.';
}

$phone = $get('phone');
if ($phone !== '' && !preg_match('/^\+?[\d\s\-()\/.]{7,20}$/', $phone)) {
    $errors['phone'] = 'Please enter a valid phone number.';
}

$message = $get('message');
if (strlen($message) < 10) {
    $errors['message'] = 'Message must be at least 10 characters.';
} elseif (strlen($message) > 2000) {
    $errors['message'] = 'Message is too long (max 2 000 characters).';
}

if (!empty($errors)) {
    http_response_code(422);
    exit(json_encode(['success' => false, 'errors' => $errors]));
}



$submission = [
    'timestamp'  => date('Y-m-d H:i:s'),
    'ip'         => $_SERVER['REMOTE_ADDR'] ?? 'unknown',
    'name'       => $name,
    'email'      => $email,
    'phone'      => $phone,
    'message'    => $message,
];

$logFile = __DIR__ . '/contact_submissions.log';
$logLine = json_encode($submission, JSON_UNESCAPED_UNICODE) . PHP_EOL;

if (file_put_contents($logFile, $logLine, FILE_APPEND | LOCK_EX) === false) {
    error_log("ContactForm: failed to write to log file {$logFile}");
    http_response_code(500);
    exit(json_encode(['success' => false, 'errors' => ['_' => 'Server error. Please try again.']]));
}

http_response_code(200);
echo json_encode(['success' => true]);
