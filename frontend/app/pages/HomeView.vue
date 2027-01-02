<template>
  <main>
    <h1>Randnotiz</h1>
    <p>Arbeitsbereich für die Begutachtung von Seminararbeiten.</p>
  </main>
</template>

<style scoped>
main {
  max-inline-size: 64rem;
  margin-inline: auto;
  padding: clamp(2rem, 9vw, 7rem) clamp(1.25rem, 5vw, 3rem);
}

h1 {
  margin: 0;
  font-family: Georgia, serif;
  font-size: clamp(2.5rem, 8vw, 5rem);
  font-weight: 400;
  line-height: 1.1;
}

p {
  margin-block: 1rem 0;
  max-inline-size: 42ch;
}
</style>
