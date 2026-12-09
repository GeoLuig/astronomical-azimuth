export const title = 'Revitalizing Astronomical Azimuth Determination: Integrating Modern Computing with Traditional Techniques';
export const paper = 'https://doi.org/10.3390/s25061871';
export const repository = 'https://github.com/GeoLuig/astronomical-azimuth';
export const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');

export const calculators = {
  stars: { title: 'Stars', description: 'Compute the horizontal coordinates of stars selected by their Hipparcos catalogue number.' },
  planets: { title: 'Planets', description: 'Compute the horizontal coordinates of Venus, Mars, Jupiter and Saturn.' },
  moon: { title: 'Moon', description: 'Compute the lunar center and limb azimuths, angular diameter and illuminated fraction.' },
};
