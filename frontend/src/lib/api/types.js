/*
 * Objets documentés à partir du schéma OpenAPI de l'API (`/openapi.json`,
 * jalon M5). Aucune règle financière n'est dupliquée ici : ce sont uniquement
 * des formes de données pour l'éditeur et la documentation.
 */

/** @typedef {'super_admin'|'director'|'accountant'|'secretary'|'teacher'|'parent'} Role */
/** @typedef {'enrolled'|'transferred'|'dropped'} StudentStatus */
/** @typedef {'unpaid'|'partial'|'paid'|'cancelled'} StudentFeeStatus */
/** @typedef {'cash'|'mobile_money'|'bank'|'cheque'} PaymentMethod */
/** @typedef {'valid'|'cancelled'} PaymentStatus */
/** @typedef {'pending'|'approved'|'rejected'} CancellationStatus */
/** @typedef {'open'|'approved'} CashClosingStatus */
/** @typedef {'pending'|'sent'} ReminderStatus */
/** @typedef {'whatsapp'|'sms'} ReminderChannel */
/** @typedef {'pending'|'fulfilled'|'cancelled'} PromiseStatus */
/** @typedef {'day'|'week'|'month'} DashboardPeriod */
/** @typedef {'csv'|'xlsx'|'pdf'} ExportFormat */

/**
 * @template T
 * @typedef {{items: T[], total: number, page: number, page_size: number}} Paginated
 */

/** @typedef {{code: string, message: string, details?: object}} ApiErrorBody */

/** @typedef {{access_token: string, token_type: string, expires_in: number}} TokenResponse */

/**
 * @typedef {object} User
 * @property {string} id
 * @property {string|null} school_id
 * @property {string} full_name
 * @property {string|null} email
 * @property {string|null} phone
 * @property {Role} role
 * @property {boolean} is_active
 * @property {string} created_at
 */

/**
 * @typedef {object} School
 * @property {string} id
 * @property {string} name
 * @property {string|null} logo_url
 * @property {string|null} address
 * @property {string|null} phone
 * @property {string|null} receipt_header
 */

/**
 * @typedef {object} AcademicYear
 * @property {string} id
 * @property {string} label
 * @property {string} start_date
 * @property {string} end_date
 * @property {boolean} is_current
 * @property {string|null} closed_at
 */

/** @typedef {{id: string, name: string, position: number}} Level */
/** @typedef {{id: string, academic_year_id: string, level_id: string, name: string, capacity: number|null}} Classroom */

/**
 * @typedef {object} Student
 * @property {string} id
 * @property {string} academic_year_id
 * @property {string} matricule
 * @property {string} last_name
 * @property {string} first_name
 * @property {string|null} birth_date
 * @property {string|null} sex
 * @property {StudentStatus} status
 * @property {string|null} archived_at
 */

/**
 * @typedef {object} Enrollment
 * @property {string} id
 * @property {string} student_id
 * @property {string} academic_year_id
 * @property {string} classroom_id
 * @property {'active'|'transferred'|'dropped'} status
 */

/** @typedef {{id: string, full_name: string, phone: string, is_whatsapp: boolean, email: string|null}} Guardian */

/**
 * @typedef {object} StudentFee
 * @property {string} id
 * @property {string} enrollment_id
 * @property {string} label
 * @property {string} due_date
 * @property {number} amount_due
 * @property {number} discount_amount
 * @property {number} amount_paid
 * @property {StudentFeeStatus} status
 */

/**
 * @typedef {object} FeeSchedule
 * @property {string} id
 * @property {string} academic_year_id
 * @property {string} level_id
 * @property {string} fee_type_id
 * @property {number} total_amount
 * @property {{id: string, rank: number, due_date: string, amount: number}[]} lines
 */

/**
 * @typedef {object} Payment
 * @property {string} id
 * @property {string} student_id
 * @property {string} enrollment_id
 * @property {number} amount
 * @property {PaymentMethod} method
 * @property {string|null} reference
 * @property {string} paid_at
 * @property {string|null} payer_name
 * @property {PaymentStatus} status
 * @property {number} unallocated_amount
 * @property {string|null} receipt_number
 */

/** @typedef {{id: string, payment_id: string, number: string, issued_at: string, cancelled_at: string|null, verify_url: string}} Receipt */

/**
 * @typedef {object} Overdue
 * @property {string} fee_id
 * @property {string} student_id
 * @property {string} matricule
 * @property {string} student_name
 * @property {string} classroom_name
 * @property {string} level_name
 * @property {string} fee_label
 * @property {string} due_date
 * @property {number} days_late
 * @property {number} balance
 */

/** @typedef {{id: string, name: string, body: string, archived_at: string|null}} ReminderTemplate */

/**
 * @typedef {object} Reminder
 * @property {string} id
 * @property {string} student_id
 * @property {string} student_name
 * @property {string|null} guardian_phone
 * @property {ReminderChannel} channel
 * @property {string} body
 * @property {string|null} whatsapp_url
 * @property {ReminderStatus} status
 * @property {string} created_at
 * @property {string|null} sent_at
 */

/** @typedef {{id: string, student_id: string, student_name: string, promised_date: string, amount: number, status: PromiseStatus, note: string|null}} Promise */

/**
 * @typedef {object} Statement
 * @property {string} matricule
 * @property {string} student_name
 * @property {string|null} classroom_name
 * @property {string|null} academic_year_label
 * @property {number} total_due
 * @property {number} total_paid
 * @property {number} balance
 * @property {number} overdue_amount
 * @property {StudentFee[]} fees
 * @property {Payment[]} payments
 * @property {Reminder[]} reminders
 * @property {Promise[]} promises
 */

/** @typedef {{entity_id: string, name: string, expected_amount: number, collected_amount: number, outstanding_amount: number, recovery_rate: number}} RateRow */

/**
 * @typedef {object} DashboardSummary
 * @property {DashboardPeriod} period
 * @property {string} period_start
 * @property {string} period_end
 * @property {number} expected_amount
 * @property {number} collected_amount
 * @property {number} outstanding_amount
 * @property {number} recovery_rate
 * @property {number} collected_today
 * @property {number} collected_week
 * @property {number} collected_month
 * @property {{student_id: string, matricule: string, student_name: string, amount: number}[]} largest_overdue
 * @property {RateRow[]} by_classroom
 * @property {RateRow[]} by_level
 */

/** @typedef {{dry_run: boolean, total: number, created: number, failed: number, errors: object[], lines: object[], accounts?: object[]}} ImportReport */

export {}
