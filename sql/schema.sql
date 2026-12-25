CREATE TABLE IF NOT EXISTS supplier (
 supplier_id INT PRIMARY KEY, supplier VARCHAR(60) UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS machine (
 machine_id INT PRIMARY KEY, machine VARCHAR(20) UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS technician (
 operator_id INT PRIMARY KEY, operator_code VARCHAR(20) UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS work_order (
 order_id INT PRIMARY KEY, supplier_id INT NOT NULL,
 FOREIGN KEY (supplier_id) REFERENCES supplier(supplier_id)
);
CREATE TABLE IF NOT EXISTS sample_group (
 group_id INT PRIMARY KEY, sampled_at DATETIME UNIQUE NOT NULL,
 order_id INT NOT NULL, machine_id INT NOT NULL, operator_id INT NOT NULL,
 shift_name VARCHAR(12) NOT NULL CHECK (shift_name IN ('Day','Evening','Night')),
 FOREIGN KEY (order_id) REFERENCES work_order(order_id),
 FOREIGN KEY (machine_id) REFERENCES machine(machine_id),
 FOREIGN KEY (operator_id) REFERENCES technician(operator_id),
 INDEX ix_process(machine_id,sampled_at)
);
CREATE TABLE IF NOT EXISTS inspection (
 inspection_id INT PRIMARY KEY, group_id INT NOT NULL,
 diameter DECIMAL(7,4) NOT NULL CHECK(diameter>0),
 shaft_length DECIMAL(7,3) NOT NULL CHECK(shaft_length>0),
 defect VARCHAR(30) NOT NULL, disposition VARCHAR(10) NOT NULL,
 material INT NOT NULL CHECK(material>=0), labour INT NOT NULL CHECK(labour>=0),
 retest INT NOT NULL CHECK(retest>=0),
 CHECK ((disposition='Pass' AND defect='None' AND material+labour+retest=0)
 OR (disposition IN ('Rework','Scrap') AND defect<>'None' AND material+labour+retest>0)),
 FOREIGN KEY (group_id) REFERENCES sample_group(group_id),
 INDEX ix_failure(disposition,defect)
);
CREATE TABLE IF NOT EXISTS milestone (
 milestone_id INT PRIMARY KEY, order_id INT NOT NULL, stage VARCHAR(40) NOT NULL,
 planned_start DATE NOT NULL, planned_finish DATE NOT NULL, actual_finish DATE,
 UNIQUE(order_id,stage), CHECK(planned_finish>=planned_start),
 FOREIGN KEY (order_id) REFERENCES work_order(order_id)
);
CREATE TABLE IF NOT EXISTS risk (
 risk_id INT PRIMARY KEY, milestone_id INT NOT NULL, threat VARCHAR(120) NOT NULL,
 likelihood INT NOT NULL CHECK(likelihood BETWEEN 1 AND 5),
 impact INT NOT NULL CHECK(impact BETWEEN 1 AND 5),
 owner VARCHAR(50) NOT NULL, response VARCHAR(150) NOT NULL,
 FOREIGN KEY (milestone_id) REFERENCES milestone(milestone_id)
);
CREATE TABLE IF NOT EXISTS investigation (
 case_id INT AUTO_INCREMENT PRIMARY KEY, defect VARCHAR(30) NOT NULL,
 category VARCHAR(20) NOT NULL, hypothesis VARCHAR(180) NOT NULL,
 whys JSON NOT NULL, evidence TEXT NOT NULL, assessment VARCHAR(30) NOT NULL,
 logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS capa (
 action_id INT AUTO_INCREMENT PRIMARY KEY, case_id INT NOT NULL,
 action_text VARCHAR(200) NOT NULL, owner VARCHAR(60) NOT NULL,
 due_date DATE NOT NULL, status VARCHAR(25) NOT NULL CHECK(status IN ('Open','In progress','Pending review','Effective','Ineffective')),
 verification TEXT NOT NULL, reviewer VARCHAR(60) NOT NULL, reviewed_on DATE,
 revision INT NOT NULL DEFAULT 1, INDEX ix_queue(status,due_date),
 CHECK(status NOT IN ('Effective','Ineffective') OR
 (CHAR_LENGTH(TRIM(verification))>0 AND CHAR_LENGTH(TRIM(reviewer))>0 AND reviewed_on IS NOT NULL)),
 FOREIGN KEY (case_id) REFERENCES investigation(case_id)
);
