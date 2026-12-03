export async function api(path:string, init?:RequestInit) {
  const response=await fetch('/api'+path,init);
  if(!response.ok) throw new Error((await response.text()) || response.statusText);
  return response.json();
}
