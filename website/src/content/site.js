export const title = 'Revitalizing Astronomical Azimuth Determination: Integrating Modern Computing with Traditional Techniques';
export const paper = 'https://doi.org/10.3390/s25061871';
export const repository = 'https://github.com/GeoLuig/astronomical-azimuth';
export const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');

export const calculators = {
  stars: { title: 'Stars', description: 'Compute azimuth and altitude by Hipparcos catalogue number.' },
  planets: { title: 'Planets', description: 'Compute horizontal coordinates for Venus, Mars, Jupiter or Saturn.' },
  moon: { title: 'Moon', description: 'Estimate lunar center and limb azimuths, angular diameter and phase.' },
};
