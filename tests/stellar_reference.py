"""Optional independent stellar reduction with Astropy/ERFA and its bundled IERS table."""

from astropy.coordinates import AltAz, Distance, EarthLocation, SkyCoord
from astropy.time import Time
from astropy.utils import iers
from astropy import units as u

from engine.azimuth import dms_coordinate
from tests.cases import ENGINE, STARS
from tests.test_engine import residual


def reference_angles(request):
    iers.conf.auto_download = False
    ra, dec, parallax, pm_ra, pm_dec = ENGINE.catalogue[request['target']]
    # Keep the astrometry fixed when comparing independent coordinate transformations.
    star = SkyCoord(ra=ra * u.deg, dec=dec * u.deg, frame='icrs', distance=Distance(parallax=parallax * u.mas),
                    pm_ra_cosdec=pm_ra * u.mas / u.yr, pm_dec=pm_dec * u.mas / u.yr,
                    radial_velocity=0 * u.km / u.s, obstime=Time('J1991.25', scale='tdb'))
    location = EarthLocation.from_geodetic(dms_coordinate(request['longitude'], 'Longitude') * u.deg,
                                           dms_coordinate(request['latitude'], 'Latitude') * u.deg,
                                           request['elevation'] * u.m)
    t = Time(request['utc'], scale='utc')
    reference = star.apply_space_motion(new_obstime=t).transform_to(AltAz(obstime=t, location=location))
    return {'azimuth': float(reference.az.deg), 'altitude': float(reference.alt.deg)}


def main():
    for request in STARS:
        reference = reference_angles(request)
        result = ENGINE.calculate(request)['angles']
        az = residual(result['azimuth']['degrees'], reference['azimuth'])
        alt = residual(result['altitude']['degrees'], reference['altitude'])
        print(f"HIP {request['target']} {request['utc']} az {az:+.6f}, alt {alt:+.6f} arcsec")
        if max(abs(az), abs(alt)) > 1.5:
            raise AssertionError('The stellar reduction differs by more than 1.5 arcseconds.')


if __name__ == '__main__':
    main()
