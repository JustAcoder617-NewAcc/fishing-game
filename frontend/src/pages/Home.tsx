// Tela inicial do jogo. Não depende de fetch: renderiza mesmo sem backend.
export default function Home() {
  return (
    <div className="flex min-h-svh flex-col items-center justify-center gap-4 bg-[#06121f] px-6 text-center text-white">
      <h1 className="text-4xl font-semibold tracking-tight sm:text-6xl">As Seis Ilhas</h1>
      <p className="max-w-md text-sm text-white/60">
        Pesca, exploração e sobrevivência nas seis ilhas e nos sete abismos.
      </p>
    </div>
  );
}
