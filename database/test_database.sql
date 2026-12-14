
-- =====================================================
-- POSTURECARE DATABASE TESTING
-- PostgreSQL 17
-- =====================================================

BEGIN;

DO $$
DECLARE
    v_session_id INTEGER;
    v_device_a VARCHAR(36) := gen_random_uuid()::text;
    v_device_b VARCHAR(36) := gen_random_uuid()::text;
BEGIN

    -- TEST 01: Penyimpanan sesi monitoring
    INSERT INTO public.monitoring_sessions (
        device_id,
        started_at,
        ended_at,
        monitoring_seconds,
        break_seconds,
        break_count
    )
    VALUES (
        v_device_a,
        NOW() - INTERVAL '65 minutes',
        NOW(),
        3600,
        300,
        2
    )
    RETURNING id INTO v_session_id;

    -- Penyimpanan empat kategori postur
    INSERT INTO public.posture_summaries
        (session_id, posture_type, total_duration_seconds)
    VALUES
        (v_session_id, 'tegak', 2400),
        (v_session_id, 'membungkuk_ke_depan', 600),
        (v_session_id, 'condong_ke_kiri', 360),
        (v_session_id, 'condong_ke_kanan', 240);

    -- Penyimpanan peringatan
    INSERT INTO public.warning_summaries
        (session_id, posture_type, warning_count)
    VALUES
        (v_session_id, 'membungkuk_ke_depan', 3),
        (v_session_id, 'condong_ke_kiri', 1),
        (v_session_id, 'condong_ke_kanan', 1);

    -- Penyimpanan rekomendasi AI simulasi
    INSERT INTO public.ai_recommendations
        (session_id, recommendation, created_at)
    VALUES (
        v_session_id,
        'Pertahankan postur tegak dan lakukan peregangan.',
        NOW()
    );

    IF (
        SELECT COUNT(*) FROM public.posture_summaries
        WHERE session_id = v_session_id
    ) <> 4 OR (
        SELECT COUNT(*) FROM public.warning_summaries
        WHERE session_id = v_session_id
    ) <> 3 OR (
        SELECT COUNT(*) FROM public.ai_recommendations
        WHERE session_id = v_session_id
    ) <> 1 THEN
        RAISE EXCEPTION 'TEST 01 GAGAL';
    END IF;

    RAISE NOTICE 'TEST 01 LULUS: Penyimpanan data valid';


    -- TEST 02: Durasi monitoring negatif
    BEGIN
        UPDATE public.monitoring_sessions
        SET monitoring_seconds = -100
        WHERE id = v_session_id;

        RAISE EXCEPTION 'TEST 02 GAGAL';
    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'TEST 02 LULUS: Durasi negatif ditolak';
    END;


    -- TEST 03: Duplikasi rekap postur
    BEGIN
        INSERT INTO public.posture_summaries
            (session_id, posture_type, total_duration_seconds)
        VALUES (v_session_id, 'tegak', 100);

        RAISE EXCEPTION 'TEST 03 GAGAL';
    EXCEPTION
        WHEN unique_violation THEN
            RAISE NOTICE 'TEST 03 LULUS: Duplikasi postur ditolak';
    END;


    -- TEST 04: Kategori postur tidak valid
    BEGIN
        INSERT INTO public.posture_summaries
            (session_id, posture_type, total_duration_seconds)
        VALUES (v_session_id, 'tidur', 100);

        RAISE EXCEPTION 'TEST 04 GAGAL';
    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'TEST 04 LULUS: Kategori tidak valid ditolak';
    END;


    -- TEST 05: Foreign key tidak valid
    BEGIN
        INSERT INTO public.posture_summaries
            (session_id, posture_type, total_duration_seconds)
        VALUES (-1, 'tegak', 100);

        RAISE EXCEPTION 'TEST 05 GAGAL';
    EXCEPTION
        WHEN foreign_key_violation THEN
            RAISE NOTICE 'TEST 05 LULUS: Sesi tidak valid ditolak';
    END;


    -- TEST 06: Duplikasi rekomendasi AI
    BEGIN
        INSERT INTO public.ai_recommendations
            (session_id, recommendation, created_at)
        VALUES (v_session_id, 'Rekomendasi duplikat', NOW());

        RAISE EXCEPTION 'TEST 06 GAGAL';
    EXCEPTION
        WHEN unique_violation THEN
            RAISE NOTICE 'TEST 06 LULUS: Duplikasi rekomendasi ditolak';
    END;


    -- TEST 07: Peringatan pada postur tegak
    BEGIN
        INSERT INTO public.warning_summaries
            (session_id, posture_type, warning_count)
        VALUES (v_session_id, 'tegak', 1);

        RAISE EXCEPTION 'TEST 07 GAGAL';
    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'TEST 07 LULUS: Peringatan postur tegak ditolak';
    END;


    -- TEST 08: Durasi istirahat negatif
    BEGIN
        UPDATE public.monitoring_sessions
        SET break_seconds = -60
        WHERE id = v_session_id;

        RAISE EXCEPTION 'TEST 08 GAGAL';
    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'TEST 08 LULUS: Durasi istirahat negatif ditolak';
    END;


    -- TEST 09: Frekuensi istirahat negatif
    BEGIN
        UPDATE public.monitoring_sessions
        SET break_count = -1
        WHERE id = v_session_id;

        RAISE EXCEPTION 'TEST 09 GAGAL';
    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'TEST 09 LULUS: Frekuensi negatif ditolak';
    END;


    -- TEST 10: Waktu selesai tidak valid
    BEGIN
        UPDATE public.monitoring_sessions
        SET ended_at = started_at - INTERVAL '1 minute'
        WHERE id = v_session_id;

        RAISE EXCEPTION 'TEST 10 GAGAL';
    EXCEPTION
        WHEN check_violation THEN
            RAISE NOTICE 'TEST 10 LULUS: Waktu selesai tidak valid ditolak';
    END;


    -- TEST 11: Pengelompokan riwayat perangkat
    INSERT INTO public.monitoring_sessions (
        device_id,
        started_at,
        ended_at,
        monitoring_seconds
    )
    VALUES
        (
            v_device_a,
            NOW() - INTERVAL '30 minutes',
            NOW(),
            1800
        ),
        (
            v_device_b,
            NOW() - INTERVAL '45 minutes',
            NOW(),
            2700
        );

    IF (
        SELECT COUNT(*)
        FROM public.monitoring_sessions
        WHERE device_id = v_device_a
    ) = 2 AND (
        SELECT COUNT(*)
        FROM public.monitoring_sessions
        WHERE device_id = v_device_b
    ) = 1 AND (
        SELECT SUM(monitoring_seconds)
        FROM public.monitoring_sessions
        WHERE device_id = v_device_a
    ) = 5400 AND (
        SELECT SUM(monitoring_seconds)
        FROM public.monitoring_sessions
        WHERE device_id = v_device_b
    ) = 2700 THEN

        RAISE NOTICE 'TEST 11 LULUS: Pengelompokan riwayat perangkat';

    ELSE
        RAISE EXCEPTION 'TEST 11 GAGAL';
    END IF;

    RAISE NOTICE 'SELURUH 11 PENGUJIAN BERHASIL';

END $$;

-- Membatalkan seluruh penyimpanan data pengujian
ROLLBACK;
