CREATE DATABASE IF NOT EXISTS abcdesign_corp
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE abcdesign_corp;

CREATE TABLE IF NOT EXISTS pages (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    slug        VARCHAR(200) NOT NULL UNIQUE,   
    title       VARCHAR(255) NOT NULL,
    content     LONGTEXT,
    meta_title      VARCHAR(70),
    meta_description VARCHAR(160),
    is_published TINYINT(1) NOT NULL DEFAULT 0,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_published (is_published)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS services (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    icon        VARCHAR(50),
    sort_order  SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    is_active   TINYINT(1) NOT NULL DEFAULT 1,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_active_order (is_active, sort_order)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS contact_submissions (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(254) NOT NULL,
    phone       VARCHAR(30),
    message     TEXT NOT NULL,
    ip_address  VARCHAR(45),
    is_read     TINYINT(1) NOT NULL DEFAULT 0,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_unread (is_read),
    INDEX idx_email  (email)
) ENGINE=InnoDB;


INSERT INTO services (title, description, icon, sort_order) VALUES
    ('Web Design',       'Custom UI/UX design tailored to the brand.',   'palette',    1),
    ('Web Development',  'Full-stack website development.',               'code',       2),
    ('SEO Optimisation', 'On-page SEO, meta tags, and performance.',     'chart-line', 3),
    ('Support & Hosting','Ongoing maintenance and managed hosting.',      'server',     4);

INSERT INTO pages (slug, title, meta_title, meta_description, is_published) VALUES
    ('home',     'Home',     'ABC Design – Web Studio',          'Professional web design and development in Karaganda.', 1),
    ('about',    'About Us', 'About ABC Design',                 'Learn more about our team and mission.',                1),
    ('services', 'Services', 'Our Services – ABC Design',        'Web design, development, SEO and hosting.',             1),
    ('contact',  'Contact',  'Contact Us – ABC Design',          'Get in touch with ABC Design.',                         1);



SELECT id, slug, title, meta_title, meta_description
FROM   pages
WHERE  is_published = 1
ORDER BY title;

SELECT id, title, description, icon
FROM   services
WHERE  is_active = 1
ORDER BY sort_order;

SELECT COUNT(*) AS unread_count
FROM   contact_submissions
WHERE  is_read = 0;

UPDATE contact_submissions
SET    is_read = 1
WHERE  id = ?;   



SELECT
    DATE(submitted_at)          AS submission_date,
    COUNT(*)                    AS total,
    SUM(is_read = 1)            AS read_count,
    SUM(is_read = 0)            AS unread_count
FROM  contact_submissions
WHERE submitted_at >= NOW() - INTERVAL 30 DAY
GROUP BY DATE(submitted_at)
ORDER BY submission_date DESC;



ALTER TABLE pages
    ADD FULLTEXT INDEX ft_pages_content (title, content);

SELECT id, slug, title,
       MATCH(title, content) AGAINST (? IN NATURAL LANGUAGE MODE) AS relevance
FROM   pages
WHERE  is_published = 1
  AND  MATCH(title, content) AGAINST (? IN NATURAL LANGUAGE MODE)
ORDER BY relevance DESC
LIMIT 10;
