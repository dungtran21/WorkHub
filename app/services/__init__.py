from app.services import family_safe, s_defender

SERVICE_INFO = {s.SLUG: s.INFO for s in (family_safe, s_defender)}
