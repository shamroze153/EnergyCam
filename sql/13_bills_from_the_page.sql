-- Let the dashboard write an electricity bill. Run ONCE, after 06 and 08.
--
-- 9 Dec 2026 (Shamroze: "Claude na ho to bhi bill daal sakun"): a bill
-- could only be added from a command line (log_meter.py bill). The Energy
-- tab gets a form for the paper bill -- its dates, units, rupees, and in the
-- note the tariff, peak / off-peak units and MDI -- and the dashboard's role
-- gets the narrowest write that allows: adding and correcting bills, and
-- nothing else. No DELETE; it still cannot touch room_events.

GRANT SELECT, INSERT, UPDATE ON public.meter_bills TO energycam_dashboard;
GRANT USAGE, SELECT ON SEQUENCE public.meter_bills_id_seq
    TO energycam_dashboard;

DROP POLICY IF EXISTS dash_write_bills ON public.meter_bills;
CREATE POLICY dash_write_bills ON public.meter_bills
    FOR ALL TO energycam_dashboard USING (true) WITH CHECK (true);
