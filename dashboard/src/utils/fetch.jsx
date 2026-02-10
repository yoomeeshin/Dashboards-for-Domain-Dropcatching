export const fetchData = async(URL) => {
    try {
        const response = await fetch(URL);
        const data = await response.json();
        console.log(response);

        return {data: data, error: null};
    } catch(e) {
        return {data: null, error: e.message};
    } 
}