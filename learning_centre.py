"""Student learning centre and parent child-progress routes."""
from flask import abort, render_template, request, session


def register_learning_routes(app, db, roles):
    @app.route("/student/learning")
    @roles("student")
    def student_learning_centre():
        conn = db()
        student_id = session["user_id"]
        teacher_raw = request.args.get("teacher_id", "").strip()
        if teacher_raw:
            try:
                selected_teacher_id = int(teacher_raw)
            except ValueError:
                abort(400)
        else:
            selected_teacher_id = None

        teachers = conn.execute(
            """SELECT u.id, u.display_name, u.profile_picture,
                      CASE WHEN u.profile_visibility='contacts' THEN u.bio ELSE '' END AS bio,
                      COUNT(DISTINCT c.id) AS class_count
               FROM users u
               JOIN classes c ON c.teacher_id=u.id
               JOIN enrollments_academic e ON e.class_id=c.id
               WHERE e.student_id=? AND u.role='staff' AND u.is_active=TRUE
               GROUP BY u.id, u.display_name, u.profile_picture, u.bio, u.profile_visibility
               ORDER BY u.display_name""",
            (student_id,),
        ).fetchall()
        assigned_teacher_ids = {int(t["id"]) for t in teachers}
        if selected_teacher_id is not None and selected_teacher_id not in assigned_teacher_ids:
            abort(403)
        selected_teacher_name = next(
            (t["display_name"] for t in teachers if int(t["id"]) == selected_teacher_id),
            None,
        )

        classes = conn.execute(
            """SELECT c.*, u.display_name AS teacher_name, u.profile_picture AS teacher_picture
               FROM classes c
               JOIN enrollments_academic e ON e.class_id=c.id
               LEFT JOIN users u ON u.id=c.teacher_id
               WHERE e.student_id=? AND (? IS NULL OR c.teacher_id=?)
               ORDER BY c.schedule,c.name""",
            (student_id, selected_teacher_id, selected_teacher_id),
        ).fetchall()
        courses = conn.execute(
            """SELECT DISTINCT co.* FROM courses co
               JOIN classes c ON c.course_id=co.id
               JOIN enrollments_academic e ON e.class_id=c.id
               WHERE e.student_id=? AND (? IS NULL OR c.teacher_id=?)
               ORDER BY co.name""",
            (student_id, selected_teacher_id, selected_teacher_id),
        ).fetchall()
        assignments = conn.execute(
            """SELECT a.*,c.name AS class_name,u.display_name AS teacher_name,
                      s.status AS submission_status,s.score,s.feedback,s.submitted_at
               FROM assignments a
               JOIN classes c ON c.id=a.class_id
               LEFT JOIN users u ON u.id=c.teacher_id
               JOIN enrollments_academic e ON e.class_id=c.id
               LEFT JOIN assignment_submissions s
                 ON s.assignment_id=a.id AND s.student_id=?
               WHERE e.student_id=? AND (? IS NULL OR c.teacher_id=?)
               ORDER BY a.due_date,a.created_at DESC""",
            (student_id, student_id, selected_teacher_id, selected_teacher_id),
        ).fetchall()
        attendance = conn.execute(
            """SELECT a.*,c.name AS class_name,u.display_name AS teacher_name
               FROM attendance a
               JOIN classes c ON c.id=a.class_id
               LEFT JOIN users u ON u.id=c.teacher_id
               JOIN enrollments_academic e ON e.class_id=c.id
               WHERE a.student_id=? AND e.student_id=?
                 AND (? IS NULL OR c.teacher_id=?)
               ORDER BY a.lesson_date DESC LIMIT 120""",
            (student_id, student_id, selected_teacher_id, selected_teacher_id),
        ).fetchall()
        results = conn.execute(
            """SELECT r.*,c.name AS class_name,u.display_name AS teacher_name
               FROM results r JOIN classes c ON c.id=r.class_id
               LEFT JOIN users u ON u.id=c.teacher_id
               WHERE r.student_id=? AND (? IS NULL OR c.teacher_id=?)
               ORDER BY r.created_at DESC LIMIT 120""",
            (student_id, selected_teacher_id, selected_teacher_id),
        ).fetchall()
        materials = conn.execute(
            """SELECT m.*,c.name AS class_name,u.display_name AS teacher_name
               FROM learning_materials m
               JOIN classes c ON c.id=m.class_id
               LEFT JOIN users u ON u.id=c.teacher_id
               JOIN enrollments_academic e ON e.class_id=c.id
               WHERE e.student_id=? AND (? IS NULL OR c.teacher_id=?)
               ORDER BY m.created_at DESC LIMIT 100""",
            (student_id, selected_teacher_id, selected_teacher_id),
        ).fetchall()
        reports = conn.execute(
            """SELECT r.*,c.name AS class_name,u.display_name AS teacher_name
               FROM academic_reports r
               JOIN classes c ON c.id=r.class_id
               LEFT JOIN users u ON u.id=c.teacher_id
               WHERE r.student_id=? AND r.report_type='student_progress'
                 AND r.status='approved' AND (? IS NULL OR c.teacher_id=?)
               ORDER BY r.report_date DESC LIMIT 50""",
            (student_id, selected_teacher_id, selected_teacher_id),
        ).fetchall()
        return render_template(
            "student_learning.html",
            teachers=teachers,
            selected_teacher_id=selected_teacher_id,
            selected_teacher_name=selected_teacher_name,
            classes=classes,
            courses=courses,
            assignments=assignments,
            attendance=attendance,
            results=results,
            materials=materials,
            reports=reports,
        )

    @app.route("/parent/children/<int:student_id>/progress")
    @roles("parent")
    def parent_child_progress(student_id):
        conn = db()
        linked = conn.execute(
            """SELECT u.id,u.display_name,u.username FROM users u
               JOIN parent_links p ON p.student_id=u.id
               WHERE p.parent_id=? AND p.student_id=? AND u.role='student'""",
            (session["user_id"], student_id),
        ).fetchone()
        if not linked:
            abort(404)
        attendance = conn.execute(
            """SELECT a.*,c.name AS class_name FROM attendance a
               JOIN classes c ON c.id=a.class_id
               WHERE a.student_id=? ORDER BY a.lesson_date DESC LIMIT 120""",
            (student_id,),
        ).fetchall()
        results = conn.execute(
            """SELECT r.*,c.name AS class_name FROM results r
               JOIN classes c ON c.id=r.class_id
               WHERE r.student_id=? ORDER BY r.created_at DESC LIMIT 120""",
            (student_id,),
        ).fetchall()
        reports = conn.execute(
            """SELECT r.*,c.name AS class_name FROM academic_reports r
               JOIN classes c ON c.id=r.class_id
               WHERE r.student_id=? AND r.report_type='student_progress'
                 AND r.status='approved'
               ORDER BY r.report_date DESC LIMIT 50""",
            (student_id,),
        ).fetchall()
        attendance_summary = conn.execute(
            """SELECT COUNT(*) AS total,
                      SUM(CASE WHEN status='present' THEN 1 ELSE 0 END) AS present
               FROM attendance WHERE student_id=?""",
            (student_id,),
        ).fetchone()
        return render_template(
            "parent_child_progress.html",
            child=linked,
            attendance=attendance,
            results=results,
            reports=reports,
            attendance_summary=attendance_summary,
        )
